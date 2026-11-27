"""Barcha vaqt hisoblari Asia/Tashkent bo'yicha. Bazada naive (mahalliy) vaqt saqlanadi."""
from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta
from typing import Iterator
from zoneinfo import ZoneInfo

from config import config

TZ = ZoneInfo(config.timezone)
DATE_FMT = "%d.%m.%Y"


def now_local() -> datetime:
    return datetime.now(TZ).replace(tzinfo=None, microsecond=0)


def today_local() -> date:
    return now_local().date()


def trunc_minute(dt: datetime) -> datetime:
    return dt.replace(second=0, microsecond=0)


def parse_hhmm(text: str) -> time:
    m = re.fullmatch(r"\s*(\d{1,2})[:.](\d{2})\s*", text or "")
    if not m:
        raise ValueError("bad time")
    h, mi = int(m.group(1)), int(m.group(2))
    if h > 23 or mi > 59:
        raise ValueError("bad time")
    return time(h, mi)


def parse_date(text: str, today: date | None = None) -> date:
    t = (text or "").strip().lower()
    today = today or today_local()
    if t in ("bugun", "сегодня", "today"):
        return today
    if t in ("ertaga", "завтра", "tomorrow"):
        return today + timedelta(days=1)
    if t in ("kecha", "вчера"):
        return today - timedelta(days=1)
    return datetime.strptime(t, DATE_FMT).date()  # ValueError


def fmt_time(value: datetime | time | None) -> str:
    return value.strftime("%H:%M") if value else "—"


def fmt_dt(value: datetime | None) -> str:
    return value.strftime("%d.%m.%Y %H:%M") if value else "—"


def fmt_date(value: date | None) -> str:
    return value.strftime(DATE_FMT) if value else "—"


def fmt_hm(minutes: int | float) -> str:
    h, m = divmod(max(0, int(minutes)), 60)
    return f"{h}:{m:02d}"


def minutes_between(a: datetime, b: datetime) -> int:
    """a dan b gacha to'liq daqiqalar (butun songa pastga yaxlitlanadi), manfiy bo'lmaydi."""
    return max(0, int((b - a).total_seconds() // 60))


def week_bounds(d: date) -> tuple[date, date]:
    start = d - timedelta(days=d.weekday())
    return start, start + timedelta(days=6)


def month_bounds(year: int, month: int) -> tuple[date, date]:
    first = date(year, month, 1)
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    return first, nxt - timedelta(days=1)


def daterange(start: date, end: date) -> Iterator[date]:
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)
