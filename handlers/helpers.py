"""Admin va BTP admin handlerlari uchun umumiy yordamchilar."""
from __future__ import annotations

import re
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Employee, Shift
from services.schedule_service import employee_schedule
from services.settings_service import employee_hours
from utils.i18n import t
from utils.security import esc
from utils.time_utils import fmt_date, fmt_hm, fmt_time, parse_hhmm


def can_access(scope: Sequence[int] | None, btp_id: int | None) -> bool:
    """scope=None — superadmin (hammasi). Aks holda faqat o'z BTPlari."""
    return scope is None or (btp_id is not None and btp_id in scope)


async def touch_employee(session: AsyncSession, emp: Employee, actor: int, action: str, **details) -> None:
    """Xodim o'zgargach audit va Google Sheets navbatiga yozadi."""
    await session.flush()  # emp.btp_id yangilanishi uchun
    await q.add_audit(session, actor, action, "employee", emp.id, emp.btp_id, employee=emp.full_name, **details)
    await q.enqueue_sync(session, emp.btp_id, "employee", emp.id)
    await q.enqueue_sync(session, emp.btp_id, "schedule")


def emp_card(emp: Employee, lang: str, st) -> str:
    start, end, grace = employee_hours(emp, st)
    sched_start, first = employee_schedule(emp, st)
    return t(lang, "emp_card", name=esc(emp.full_name), phone=esc(emp.phone), tg=emp.telegram_id,
             status=t(lang, f"status_{emp.status}"), btp=esc(emp.btp.name) if emp.btp else "—",
             start=fmt_time(start), end=fmt_time(end), grace=grace, sdate=fmt_date(sched_start),
             first=t(lang, "state_work" if first == "work" else "state_off"))


def shift_card(sh: Shift, lang: str) -> str:
    if sh.cash_ok is None:
        cash = "—"
    else:
        cash = t(lang, "cash_ok_txt" if sh.cash_ok else "cash_bad_txt")
    return t(lang, "shift_card", name=esc(sh.employee.full_name), date=fmt_date(sh.work_date),
             cin=fmt_time(sh.check_in), cout=fmt_time(sh.check_out), late=sh.late_minutes,
             ded=sh.break_deduction, ot=fmt_hm(sh.overtime_minutes),
             worked=fmt_hm(sh.worked_minutes) if sh.check_out else "—",
             cash=cash, note=esc(sh.cash_comment or "—"),
             corrected=t(lang, "yes") if sh.corrected else t(lang, "no"))


def parse_hours(text: str):
    text = text.strip()
    if text in ("-", "—"):
        return None, None
    m = re.fullmatch(r"\s*(\d{1,2}[:.]\d{2})\s*[-–—]\s*(\d{1,2}[:.]\d{2})\s*", text)
    if not m:
        raise ValueError
    s, e = parse_hhmm(m.group(1)), parse_hhmm(m.group(2))
    if e <= s:
        raise ValueError
    return s, e
