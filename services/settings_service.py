from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time

from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from utils.time_utils import DATE_FMT, parse_hhmm

DEFAULTS: dict[str, str] = {
    "work_start": "10:00",
    "work_end": "20:00",
    "late_grace": "10",            # daqiqa
    "break_norm": "15",            # me'yoriy tanaffus, daqiqa
    "break_interval_min": "180",   # tanaffus so'rash uchun faol ish vaqti, daqiqa (3 soat)
    "schedule_anchor": "22.11.2026",
    "schedule_first_state": "work",
}
EDITABLE = ("work_start", "work_end", "late_grace", "break_norm", "break_interval_min")


@dataclass(frozen=True)
class Settings:
    work_start: time
    work_end: time
    late_grace: int
    break_norm: int
    break_interval_min: int
    schedule_anchor: date
    schedule_first_state: str


def validate_setting(key: str, value: str) -> str:
    """Qiymatni tekshiradi va normallashtirilgan holda qaytaradi. Xato bo'lsa ValueError."""
    value = value.strip()
    if key in ("work_start", "work_end"):
        return parse_hhmm(value).strftime("%H:%M")
    if key in ("late_grace", "break_norm", "break_interval_min"):
        n = int(value)
        if not 0 <= n <= 1440:
            raise ValueError("range")
        return str(n)
    raise ValueError("unknown key")


async def load_settings(session: AsyncSession) -> Settings:
    raw = {**DEFAULTS, **await q.get_settings_raw(session)}
    from datetime import datetime
    return Settings(
        work_start=parse_hhmm(raw["work_start"]),
        work_end=parse_hhmm(raw["work_end"]),
        late_grace=int(raw["late_grace"]),
        break_norm=int(raw["break_norm"]),
        break_interval_min=int(raw["break_interval_min"]),
        schedule_anchor=datetime.strptime(raw["schedule_anchor"], DATE_FMT).date(),
        schedule_first_state=raw["schedule_first_state"],
    )


def employee_hours(emp, st: Settings) -> tuple[time, time, int]:
    """Xodimning ish boshlanishi, tugashi va kechikish imtiyozi (shaxsiy yoki umumiy)."""
    return (emp.work_start or st.work_start,
            emp.work_end or st.work_end,
            emp.late_grace if emp.late_grace is not None else st.late_grace)
