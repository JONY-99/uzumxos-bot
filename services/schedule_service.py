from __future__ import annotations

from datetime import date, timedelta

from services.rules import is_work_day
from services.settings_service import Settings

Overrides = dict[tuple[int, date], str]


def employee_schedule(emp, st: Settings) -> tuple[date, str]:
    """(grafik boshlanish sanasi, o'sha kundagi holat)."""
    if emp.schedule_start:
        return emp.schedule_start, emp.schedule_first_state or "work"
    return st.schedule_anchor, st.schedule_first_state


def works_on(emp, st: Settings, d: date, overrides: Overrides | None = None) -> bool:
    """Grafik bo'yicha ish kuni (javob va almashtirishlar hisobga olinadi)."""
    if overrides:
        state = overrides.get((emp.id, d))
        if state:
            return state == "work"
    start, first = employee_schedule(emp, st)
    return is_work_day(d, start, first)


def upcoming(emp, st: Settings, start: date, days: int = 14,
             overrides: Overrides | None = None) -> list[tuple[date, bool]]:
    return [(start + timedelta(days=i), works_on(emp, st, start + timedelta(days=i), overrides))
            for i in range(days)]
