from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Break, Employee, Shift
from services.schedule_service import works_on
from services.settings_service import Settings, employee_hours
from utils.i18n import t
from utils.security import esc
from utils.time_utils import daterange, fmt_date, fmt_hm, trunc_minute
from datetime import timedelta


@dataclass
class EmployeeSummary:
    employee: Employee
    scheduled_days: int = 0
    came: int = 0
    absent: int = 0
    late_count: int = 0
    late_minutes: int = 0
    break_deduction: int = 0
    overtime: int = 0
    worked: int = 0
    breaks: int = 0


@dataclass
class Report:
    start: date
    end: date
    btp_name: str | None = None
    summaries: list[EmployeeSummary] = field(default_factory=list)
    shifts: list[Shift] = field(default_factory=list)
    breaks: list[Break] = field(default_factory=list)
    absent: list[tuple[Employee, date]] = field(default_factory=list)

    @property
    def cash_issues(self) -> int:
        return sum(1 for sh in self.shifts if sh.cash_ok is False)

    @property
    def totals(self) -> dict[str, int]:
        keys = ("scheduled_days", "came", "absent", "late_count", "late_minutes",
                "break_deduction", "overtime", "worked", "breaks")
        return {k: sum(getattr(s, k) for s in self.summaries) for k in keys}


async def build_report(session: AsyncSession, start: date, end: date, st: Settings, now: datetime,
                       btp_id: int | None = None, emp_id: int | None = None) -> Report:
    btp = await q.get_btp(session, btp_id) if btp_id else None
    report = Report(start=start, end=end, btp_name=btp.name if btp else None)
    employees = await q.list_employees(session, ("approved",), btp_id, emp_id)
    shifts = await q.get_shifts(session, start, end, btp_id, emp_id)
    breaks = await q.get_breaks(session, start, end, btp_id, emp_id)
    report.shifts, report.breaks = list(shifts), list(breaks)

    by_emp: dict[int, dict[date, Shift]] = {}
    for s in shifts:
        by_emp.setdefault(s.employee_id, {})[s.work_date] = s
    brk_count: dict[int, int] = {}
    for b in breaks:
        if b.status in ("active", "finished"):
            brk_count[b.employee_id] = brk_count.get(b.employee_id, 0) + 1

    today = now.date()
    overrides = await q.get_overrides(session, start, end)
    for emp in employees:
        summ = EmployeeSummary(employee=emp, breaks=brk_count.get(emp.id, 0))
        first_day = emp.approved_at.date() if emp.approved_at else start
        start_t, _, grace = employee_hours(emp, st)
        shifts_by_date = by_emp.get(emp.id, {})
        for d in daterange(max(start, first_day), min(end, today)):
            if not works_on(emp, st, d, overrides):
                continue
            sh = shifts_by_date.get(d)
            if d == today and not sh:
                deadline = datetime.combine(d, start_t) + timedelta(minutes=grace)
                if trunc_minute(now) <= deadline:
                    continue  # hali kelish vaqti o'tmagan
            summ.scheduled_days += 1
            if not sh:
                summ.absent += 1
                report.absent.append((emp, d))
        for d, sh in shifts_by_date.items():
            summ.came += 1
            summ.worked += sh.worked_minutes
            summ.overtime += sh.overtime_minutes
            summ.break_deduction += sh.break_deduction
            if sh.late_minutes > 0:
                summ.late_count += 1
                summ.late_minutes += sh.late_minutes
        report.summaries.append(summ)
    return report


def _period(r: Report) -> str:
    return fmt_date(r.start) if r.start == r.end else f"{fmt_date(r.start)} — {fmt_date(r.end)}"


def format_text(r: Report, lang: str, limit: int = 15) -> str:
    tot = r.totals
    lines = [t(lang, "rep_title", period=_period(r),
               btp=esc(r.btp_name) if r.btp_name else t(lang, "rep_all_btp")), ""]
    lines.append(t(lang, "rep_totals", emps=len(r.summaries), came=tot["came"], absent=tot["absent"],
                   late_c=tot["late_count"], late_m=tot["late_minutes"],
                   ded=tot["break_deduction"], ot=fmt_hm(tot["overtime"]),
                   worked=fmt_hm(tot["worked"]), brk=tot["breaks"], cash=r.cash_issues))

    late = sorted((s for s in r.summaries if s.late_count), key=lambda s: -s.late_minutes)
    if late:
        lines += ["", t(lang, "rep_late_head")]
        for s in late[:limit]:
            lines.append(f" • {esc(s.employee.full_name)} — {s.late_count}× / {s.late_minutes} {t(lang, 'min')}")
        if len(late) > limit:
            lines.append(" …")

    if r.absent:
        grouped: dict[int, list[date]] = {}
        names: dict[int, str] = {}
        for emp, d in r.absent:
            grouped.setdefault(emp.id, []).append(d)
            names[emp.id] = emp.full_name
        lines += ["", t(lang, "rep_absent_head")]
        for i, (eid, days) in enumerate(grouped.items()):
            if i >= limit:
                lines.append(" …")
                break
            shown = ", ".join(d.strftime("%d.%m") for d in days[:8]) + (" …" if len(days) > 8 else "")
            lines.append(f" • {esc(names[eid])} — {shown}")

    ot = sorted((s for s in r.summaries if s.overtime), key=lambda s: -s.overtime)
    if ot:
        lines += ["", t(lang, "rep_ot_head")]
        for s in ot[:limit]:
            lines.append(f" • {esc(s.employee.full_name)} — {fmt_hm(s.overtime)}")
        if len(ot) > limit:
            lines.append(" …")

    ded = sorted((s for s in r.summaries if s.break_deduction), key=lambda s: -s.break_deduction)
    if ded:
        lines += ["", t(lang, "rep_ded_head")]
        for s in ded[:limit]:
            lines.append(f" • {esc(s.employee.full_name)} — {s.break_deduction} {t(lang, 'min')}")
        if len(ded) > limit:
            lines.append(" …")
    return "\n".join(lines)


def format_employee_text(r: Report, lang: str) -> str:
    """Bitta xodim uchun qisqa hisobot."""
    s = r.summaries[0] if r.summaries else None
    if not s:
        return t(lang, "rep_empty")
    return t(lang, "rep_employee", period=_period(r), planned=s.scheduled_days, came=s.came,
             absent=s.absent, late_c=s.late_count, late_m=s.late_minutes, ded=s.break_deduction,
             ot=fmt_hm(s.overtime), worked=fmt_hm(s.worked), brk=s.breaks)
