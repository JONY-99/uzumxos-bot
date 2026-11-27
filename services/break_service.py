from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Break, Employee, Shift
from services.attendance_service import enqueue_shift_sync
from services.rules import break_deduction
from services.settings_service import Settings
from utils.time_utils import minutes_between


@dataclass
class Eligibility:
    ok: bool
    code: str            # ok | pending | approved | active | too_early
    remaining_min: int = 0
    current: Break | None = None


async def eligibility(session: AsyncSession, shift: Shift, st: Settings, now: datetime) -> Eligibility:
    cur = await q.get_current_break(session, shift.id)
    if cur:
        return Eligibility(False, cur.status, 0, cur)
    ref = await q.last_break_end(session, shift.id) or shift.check_in
    need = timedelta(minutes=st.break_interval_min)
    elapsed = now - ref
    if elapsed < need:
        return Eligibility(False, "too_early", math.ceil((need - elapsed).total_seconds() / 60))
    return Eligibility(True, "ok")


async def _sync(session: AsyncSession, brk: Break) -> None:
    await q.enqueue_sync(session, brk.shift.btp_id, "break", brk.id)


async def request_break(session: AsyncSession, emp: Employee, shift: Shift, now: datetime) -> Break:
    brk = Break(shift=shift, employee=emp, status="pending", requested_at=now)
    session.add(brk)
    await session.flush()
    await q.add_audit(session, emp.telegram_id, "break_request", "break", brk.id, shift.btp_id,
                      employee=emp.full_name)
    await _sync(session, brk)
    return brk


async def decide(session: AsyncSession, brk: Break, approve: bool, admin_id: int, now: datetime) -> bool:
    """Faqat 'pending' holatdagi so'rovni hal qiladi. Qaytadan bosilsa False."""
    if brk.status != "pending":
        return False
    brk.status = "approved" if approve else "rejected"
    brk.decided_at = now
    await q.add_audit(session, admin_id, "break_approve" if approve else "break_reject", "break",
                      brk.id, brk.shift.btp_id, employee=brk.employee.full_name)
    await _sync(session, brk)
    return True


async def start_break(session: AsyncSession, brk: Break, now: datetime) -> bool:
    """Xodim 'Chiqdim' bosganda taymer boshlanadi."""
    if brk.status != "approved":
        return False
    brk.status = "active"
    brk.started_at = now
    await q.add_audit(session, brk.employee.telegram_id, "break_start", "break", brk.id,
                      brk.shift.btp_id, employee=brk.employee.full_name)
    await _sync(session, brk)
    return True


async def finish_break(session: AsyncSession, brk: Break, photo_id: str, now: datetime,
                       st: Settings) -> bool:
    if brk.status != "active" or not brk.started_at:
        return False
    brk.duration_minutes = minutes_between(brk.started_at, now)
    brk.deduction_minutes = break_deduction(brk.duration_minutes, st.break_norm)
    brk.ended_at = now
    brk.return_photo = photo_id
    brk.status = "finished"
    await session.flush()
    brk.shift.break_deduction = await q.sum_deductions(session, brk.shift_id)
    await q.add_audit(session, brk.employee.telegram_id, "break_end", "break", brk.id,
                      brk.shift.btp_id, employee=brk.employee.full_name,
                      duration=brk.duration_minutes, deduction=brk.deduction_minutes)
    await _sync(session, brk)
    await enqueue_shift_sync(session, brk.shift)
    return True
