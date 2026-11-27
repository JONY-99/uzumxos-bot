from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Employee, Shift
from services.rules import calc_late
from services.settings_service import Settings, employee_hours
from utils.time_utils import minutes_between


@dataclass
class Result:
    ok: bool
    code: str = "ok"
    shift: Shift | None = None
    extra: dict = field(default_factory=dict)


async def enqueue_shift_sync(session: AsyncSession, shift: Shift) -> None:
    await q.enqueue_sync(session, shift.btp_id, "shift", shift.id)
    await q.enqueue_sync(session, shift.btp_id, "monthly", extra=shift.work_date.strftime("%Y-%m"))


async def recalc_shift(session: AsyncSession, shift: Shift, emp: Employee, st: Settings) -> None:
    """Kechikish, tanaffus ayirmasi, ishlangan va ortiqcha vaqtni qayta hisoblaydi."""
    start, end, grace = employee_hours(emp, st)
    shift.late_minutes = calc_late(shift.check_in, shift.work_date, start, grace)
    shift.break_deduction = await q.sum_deductions(session, shift.id)
    if shift.check_out:
        end_dt = datetime.combine(shift.work_date, end)
        total = minutes_between(shift.check_in, shift.check_out)
        shift.worked_minutes = max(0, total - shift.break_deduction)
        shift.overtime_minutes = minutes_between(end_dt, shift.check_out)
    else:
        shift.worked_minutes = 0
        shift.overtime_minutes = 0


async def close_stale_shifts(session: AsyncSession, now: datetime, st: Settings) -> list[Shift]:
    """Oldingi kunlarda yopilmay qolgan smenalarni ish tugash vaqti bilan yopadi."""
    closed: list[Shift] = []
    for shift in await q.get_stale_open_shifts(session, now.date()):
        emp = shift.employee
        _, end, _ = employee_hours(emp, st)
        out = max(datetime.combine(shift.work_date, end), shift.check_in)
        cur = await q.get_current_break(session, shift.id)
        if cur:
            cur.status = "cancelled"
        shift.check_out = out
        shift.status = "closed"
        shift.corrected = True
        await recalc_shift(session, shift, emp, st)
        await q.add_audit(session, 0, "auto_close", "shift", shift.id, shift.btp_id,
                          employee=emp.full_name, check_out=out)
        await enqueue_shift_sync(session, shift)
        closed.append(shift)
    return closed


async def precheck_in(session: AsyncSession, emp: Employee, st: Settings, now: datetime) -> Result:
    await close_stale_shifts(session, now, st)
    existing = await q.get_shift_on(session, emp.id, now.date())
    if existing:
        return Result(False, "already", existing)
    return Result(True)  # dam kuni ham, ish kuni ham farqi yo'q: kelgan bo'lsa — ishga chiqqan


async def check_in(session: AsyncSession, emp: Employee, st: Settings, now: datetime,
                   photo_id: str) -> Result:
    res = await precheck_in(session, emp, st, now)
    if not res.ok:
        return res
    start, _, grace = employee_hours(emp, st)
    late = calc_late(now, now.date(), start, grace)
    shift = Shift(employee=emp, btp=emp.btp, work_date=now.date(), check_in=now,
                  check_in_photo=photo_id, late_minutes=late, status="open")
    session.add(shift)
    await session.flush()
    await q.add_audit(session, emp.telegram_id, "check_in", "shift", shift.id, emp.btp_id,
                      employee=emp.full_name, late=late)
    await enqueue_shift_sync(session, shift)
    return Result(True, "ok", shift, {"late": late, "start": start, "grace": grace})


async def check_out(session: AsyncSession, emp: Employee, st: Settings, now: datetime,
                    photo_id: str, cash_ok: bool | None = None, cash_comment: str | None = None) -> Result:
    shift = await q.get_open_shift(session, emp.id)
    if not shift:
        return Result(False, "no_shift")
    cur = await q.get_current_break(session, shift.id)
    if cur and cur.status == "active":
        return Result(False, "break_active", shift)
    if cur:  # kutilayotgan yoki boshlanmagan tanaffus bekor qilinadi
        cur.status = "cancelled"
        await q.enqueue_sync(session, shift.btp_id, "break", cur.id)
    shift.check_out = now
    shift.check_out_photo = photo_id
    shift.status = "closed"
    shift.cash_ok = cash_ok
    shift.cash_comment = cash_comment
    await recalc_shift(session, shift, emp, st)
    await q.add_audit(session, emp.telegram_id, "check_out", "shift", shift.id, shift.btp_id,
                      employee=emp.full_name, worked=shift.worked_minutes,
                      overtime=shift.overtime_minutes, cash_ok=cash_ok, cash=cash_comment or "")
    await enqueue_shift_sync(session, shift)
    return Result(True, "ok", shift)
