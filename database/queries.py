"""Barcha SQL so'rovlar shu yerda."""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from typing import Optional, Sequence

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from database.models import (AuditLog, Break, Btp, BtpAdmin, Employee, LeaveRequest, ScheduleOverride,
                             SentReminder, Setting, Shift, SyncItem)
from utils.time_utils import now_local


# ---------------------------------------------------------------- settings
async def get_settings_raw(session: AsyncSession) -> dict[str, str]:
    rows = (await session.execute(select(Setting))).scalars().all()
    return {r.key: r.value for r in rows}


async def set_setting(session: AsyncSession, key: str, value: str) -> None:
    row = await session.get(Setting, key)
    if row:
        row.value = value
    else:
        session.add(Setting(key=key, value=value))


async def get_admin_lang(session: AsyncSession) -> str:
    row = await session.get(Setting, "admin_lang")
    return row.value if row and row.value in ("uz", "ru") else "uz"


async def admin_lang_is_set(session: AsyncSession) -> bool:
    row = await session.get(Setting, "admin_lang")
    return bool(row and row.value in ("uz", "ru"))


# ---------------------------------------------------------------- btp
async def list_btps(session: AsyncSession, only_active: bool = False) -> Sequence[Btp]:
    stmt = select(Btp).order_by(Btp.name)
    if only_active:
        stmt = stmt.where(Btp.is_active.is_(True))
    return (await session.execute(stmt)).scalars().all()


async def get_btp(session: AsyncSession, btp_id: int) -> Optional[Btp]:
    return await session.get(Btp, btp_id)


async def get_btp_by_name(session: AsyncSession, name: str) -> Optional[Btp]:
    return (await session.execute(select(Btp).where(func.lower(Btp.name) == name.lower()))
            ).scalar_one_or_none()


async def count_btp_employees(session: AsyncSession, btp_id: int) -> int:
    return (await session.execute(
        select(func.count(Employee.id)).where(Employee.btp_id == btp_id,
                                              Employee.status == "approved"))).scalar_one()


# ---------------------------------------------------------------- employees
async def get_employee_by_tg(session: AsyncSession, tg_id: int) -> Optional[Employee]:
    return (await session.execute(select(Employee).where(Employee.telegram_id == tg_id))
            ).scalar_one_or_none()


async def get_employee(session: AsyncSession, emp_id: int) -> Optional[Employee]:
    return await session.get(Employee, emp_id)


async def list_employees(session: AsyncSession, statuses: Sequence[str] | None = None,
                         btp_id: int | None = None, emp_id: int | None = None,
                         btp_ids: Sequence[int] | None = None) -> Sequence[Employee]:
    stmt = select(Employee).order_by(Employee.full_name)
    if statuses:
        stmt = stmt.where(Employee.status.in_(statuses))
    if btp_id is not None:
        stmt = stmt.where(Employee.btp_id == btp_id)
    if btp_ids is not None:
        stmt = stmt.where(Employee.btp_id.in_(list(btp_ids)))
    if emp_id is not None:
        stmt = stmt.where(Employee.id == emp_id)
    return (await session.execute(stmt)).scalars().all()


# ---------------------------------------------------------------- shifts
async def get_open_shift(session: AsyncSession, emp_id: int) -> Optional[Shift]:
    return (await session.execute(
        select(Shift).where(Shift.employee_id == emp_id, Shift.status == "open")
        .order_by(Shift.check_in.desc()).limit(1))).scalar_one_or_none()


async def get_shift_on(session: AsyncSession, emp_id: int, d: date) -> Optional[Shift]:
    return (await session.execute(
        select(Shift).where(Shift.employee_id == emp_id, Shift.work_date == d))
            ).scalar_one_or_none()


async def get_shift(session: AsyncSession, shift_id: int) -> Optional[Shift]:
    return await session.get(Shift, shift_id)


async def get_shifts(session: AsyncSession, start: date, end: date, btp_id: int | None = None,
                     emp_id: int | None = None) -> Sequence[Shift]:
    stmt = select(Shift).where(Shift.work_date >= start, Shift.work_date <= end)
    if btp_id is not None:
        stmt = stmt.where(Shift.employee.has(Employee.btp_id == btp_id))
    if emp_id is not None:
        stmt = stmt.where(Shift.employee_id == emp_id)
    stmt = stmt.order_by(Shift.work_date, Shift.check_in)
    return (await session.execute(stmt)).scalars().all()


async def get_stale_open_shifts(session: AsyncSession, today: date) -> Sequence[Shift]:
    return (await session.execute(
        select(Shift).where(Shift.status == "open", Shift.work_date < today))).scalars().all()


async def get_open_shifts_on(session: AsyncSession, d: date) -> Sequence[Shift]:
    return (await session.execute(
        select(Shift).where(Shift.status == "open", Shift.work_date == d))).scalars().all()


# ---------------------------------------------------------------- breaks
async def get_break(session: AsyncSession, break_id: int) -> Optional[Break]:
    return await session.get(Break, break_id)


async def get_current_break(session: AsyncSession, shift_id: int) -> Optional[Break]:
    return (await session.execute(
        select(Break).where(Break.shift_id == shift_id,
                            Break.status.in_(("pending", "approved", "active")))
        .order_by(Break.id.desc()).limit(1))).scalar_one_or_none()


async def last_break_end(session: AsyncSession, shift_id: int) -> Optional[datetime]:
    return (await session.execute(
        select(func.max(Break.ended_at)).where(Break.shift_id == shift_id,
                                               Break.status == "finished"))).scalar_one_or_none()


async def sum_deductions(session: AsyncSession, shift_id: int) -> int:
    return int((await session.execute(
        select(func.coalesce(func.sum(Break.deduction_minutes), 0))
        .where(Break.shift_id == shift_id, Break.status == "finished"))).scalar_one())


async def get_breaks(session: AsyncSession, start: date, end: date, btp_id: int | None = None,
                     emp_id: int | None = None, statuses: Sequence[str] | None = None) -> Sequence[Break]:
    stmt = select(Break).where(Break.shift.has(and_(Shift.work_date >= start, Shift.work_date <= end)))
    if btp_id is not None:
        stmt = stmt.where(Break.employee.has(Employee.btp_id == btp_id))
    if emp_id is not None:
        stmt = stmt.where(Break.employee_id == emp_id)
    if statuses:
        stmt = stmt.where(Break.status.in_(statuses))
    return (await session.execute(stmt.order_by(Break.requested_at))).scalars().all()


async def get_overrun_breaks(session: AsyncSession, now: datetime, norm_min: int) -> Sequence[Break]:
    cutoff = now - timedelta(minutes=norm_min)
    return (await session.execute(
        select(Break).where(Break.status == "active", Break.overrun_notified.is_(False),
                            Break.started_at <= cutoff))).scalars().all()


# ---------------------------------------------------------------- audit / sync / reminders
async def add_audit(session: AsyncSession, actor_id: int, action: str, entity: str,
                    entity_id: int | None = None, btp_id: int | None = None, **details) -> AuditLog:
    row = AuditLog(actor_id=actor_id, action=action, entity=entity, entity_id=entity_id,
                   btp_id=btp_id, details=json.dumps(details, ensure_ascii=False, default=str))
    session.add(row)
    await session.flush()
    if btp_id:
        await enqueue_sync(session, btp_id, "audit", row.id)
    return row


async def enqueue_sync(session: AsyncSession, btp_id: int | None, kind: str,
                       ref_id: int | None = None, extra: str | None = None) -> None:
    """Google Sheets navbatiga qo'shadi. Bir xil kutilayotgan yozuvlar birlashtiriladi."""
    if not btp_id or config.sheets_mode == "off":
        return
    exists = (await session.execute(
        select(SyncItem.id).where(SyncItem.btp_id == btp_id, SyncItem.kind == kind,
                                  SyncItem.ref_id == ref_id, SyncItem.extra == extra,
                                  SyncItem.status == "pending").limit(1))).first()
    if exists:
        return
    session.add(SyncItem(btp_id=btp_id, kind=kind, ref_id=ref_id, extra=extra))


async def mark_reminder(session: AsyncSession, emp_id: int, day: date, kind: str) -> bool:
    """True qaytarsa — eslatma hali yuborilmagan edi va endi belgilandi."""
    exists = (await session.execute(
        select(SentReminder.id).where(SentReminder.employee_id == emp_id,
                                      SentReminder.day == day, SentReminder.kind == kind))).first()
    if exists:
        return False
    session.add(SentReminder(employee_id=emp_id, day=day, kind=kind))
    await session.flush()
    return True


# ---------------------------------------------------------------- BTP adminlar
async def get_btp_admin_rows(session: AsyncSession, tg_id: int) -> Sequence[BtpAdmin]:
    return (await session.execute(
        select(BtpAdmin).where(BtpAdmin.telegram_id == tg_id, BtpAdmin.is_active.is_(True))
        .order_by(BtpAdmin.id))).scalars().all()


async def get_btp_admins_for_btp(session: AsyncSession, btp_id: int) -> Sequence[BtpAdmin]:
    return (await session.execute(
        select(BtpAdmin).where(BtpAdmin.btp_id == btp_id, BtpAdmin.is_active.is_(True)))).scalars().all()


async def list_btp_admins(session: AsyncSession) -> Sequence[BtpAdmin]:
    return (await session.execute(select(BtpAdmin).order_by(BtpAdmin.full_name, BtpAdmin.id))).scalars().all()


async def get_btp_admin(session: AsyncSession, row_id: int) -> Optional[BtpAdmin]:
    return await session.get(BtpAdmin, row_id)


# ---------------------------------------------------------------- grafik istisnolari / javob
async def get_overrides(session: AsyncSession, start: date, end: date,
                        emp_ids: Sequence[int] | None = None) -> dict[tuple[int, date], str]:
    stmt = select(ScheduleOverride).where(ScheduleOverride.day >= start, ScheduleOverride.day <= end)
    if emp_ids is not None:
        stmt = stmt.where(ScheduleOverride.employee_id.in_(list(emp_ids)))
    rows = (await session.execute(stmt)).scalars().all()
    return {(r.employee_id, r.day): r.state for r in rows}


async def set_override(session: AsyncSession, emp_id: int, day: date, state: str, kind: str,
                       leave_id: int | None = None) -> None:
    row = (await session.execute(select(ScheduleOverride).where(
        ScheduleOverride.employee_id == emp_id, ScheduleOverride.day == day))).scalar_one_or_none()
    if row:
        row.state, row.kind, row.leave_id = state, kind, leave_id
    else:
        session.add(ScheduleOverride(employee_id=emp_id, day=day, state=state, kind=kind, leave_id=leave_id))


async def get_leave(session: AsyncSession, leave_id: int) -> Optional[LeaveRequest]:
    return await session.get(LeaveRequest, leave_id)


async def list_pending_leaves(session: AsyncSession, btp_ids: Sequence[int] | None = None) -> Sequence[LeaveRequest]:
    stmt = select(LeaveRequest).where(LeaveRequest.status == "pending").order_by(LeaveRequest.day)
    if btp_ids is not None:
        stmt = stmt.where(LeaveRequest.btp_id.in_(list(btp_ids)))
    return (await session.execute(stmt)).scalars().all()


async def has_active_leave(session: AsyncSession, emp_id: int, day: date) -> bool:
    return (await session.execute(
        select(LeaveRequest.id).where(LeaveRequest.employee_id == emp_id, LeaveRequest.day == day,
                                      LeaveRequest.status.in_(("pending", "approved"))).limit(1))
            ).first() is not None
