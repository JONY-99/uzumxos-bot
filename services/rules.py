"""Sof biznes qoidalari (bazaga bog'liq emas, osongina sinanadi)."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta


def is_work_day(d: date, start: date, first_state: str = "work") -> bool:
    """2 kun ish / 2 kun dam. `start` kunidagi holat `first_state` ('work' | 'off')."""
    pos = (d - start).days % 4  # manfiy kunlar uchun ham to'g'ri ishlaydi
    works = pos < 2
    return works if first_state == "work" else not works


def calc_late(check_in: datetime, work_date: date, work_start: time, grace_min: int) -> int:
    """Kechikish daqiqalari. Imtiyozdan (daqiqa aniqligida) oshsa, ish boshlanishidan hisoblanadi."""
    start_dt = datetime.combine(work_date, work_start)
    check_min = check_in.replace(second=0, microsecond=0)
    if check_min > start_dt + timedelta(minutes=grace_min):
        return max(0, int((check_in - start_dt).total_seconds() // 60))
    return 0


def break_deduction(duration_min: int, norm_min: int) -> int:
    """Me'yordan (15 daq) oshgan qism ish vaqtidan ayriladi."""
    return max(0, int(duration_min) - int(norm_min))
