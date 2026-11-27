"""Biznes qoidalari testlari (aiogram/SQLAlchemy o'rnatilmagan bo'lsa ham ishlaydi).
Ishga tushirish: python tests/test_logic.py"""
import asyncio, csv, sys, tempfile
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import types
for name, attrs in {"aiogram": {}, "aiogram.filters": {"BaseFilter": object}, "aiogram.types": {"TelegramObject": object}}.items():
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m
from datetime import date, datetime, time, timedelta
from services.rules import is_work_day, calc_late, break_deduction
from utils.time_utils import parse_hhmm, parse_date, week_bounds, month_bounds, fmt_hm, minutes_between
from utils.security import normalize_phone

# --- 2/2 grafik (TZ 4-bo'lim jadvali)
exp = {22:True, 23:True, 24:False, 25:False, 26:True, 27:True, 28:False, 29:False, 30:True}
for day, works in exp.items():
    assert is_work_day(date(2026,11,day), date(2026,11,22), "work") == works, day
# first day = off
assert is_work_day(date(2026,11,22), date(2026,11,22), "off") is False
assert is_work_day(date(2026,11,24), date(2026,11,22), "off") is True
# grafikdan oldingi sanalar ham davriy (22.11 dan 2 kun oldin = 20,21.11 -> dam, 18-19 -> ish)
assert [is_work_day(date(2026,11,d), date(2026,11,22)) for d in (18,19,20,21)] == [True,True,False,False]

# --- kechikish (TZ 5-bo'lim: 08:00, imtiyoz 10 daq)
d = date(2026,11,26); s = time(8,0)
assert calc_late(datetime(2026,11,26,8,0), d, s, 10) == 0
assert calc_late(datetime(2026,11,26,8,10), d, s, 10) == 0
assert calc_late(datetime(2026,11,26,8,10,59), d, s, 10) == 0   # 08:10 gacha
assert calc_late(datetime(2026,11,26,8,11,0), d, s, 10) == 11   # 08:11 kechikkan
assert calc_late(datetime(2026,11,26,7,30), d, s, 10) == 0
assert calc_late(datetime(2026,11,26,10,5), date(2026,11,26), time(10,0), 10) == 0

# --- tanaffus (TZ 7-bo'lim jadvali)
for dur, ded in {10:0, 15:0, 20:5, 25:10, 30:15}.items():
    assert break_deduction(dur, 15) == ded, dur

# --- vaqt yordamchilari
assert parse_hhmm("8:05") == time(8,5) and parse_hhmm("10.00") == time(10,0)
for bad in ("24:00", "9:60", "abc", ""):
    try: parse_hhmm(bad); raise SystemExit(f"should fail {bad}")
    except ValueError: pass
assert parse_date("26.11.2026") == date(2026,11,26)
assert week_bounds(date(2026,11,26)) == (date(2026,11,23), date(2026,11,29))
assert month_bounds(2026,12) == (date(2026,12,1), date(2026,12,31))
assert fmt_hm(605) == "10:05"
assert minutes_between(datetime(2026,1,1,10,0,0), datetime(2026,1,1,10,15,59)) == 15
assert normalize_phone("90 123 45 67") == "+998901234567" and normalize_phone("+998 90 123-45-67") == "+998901234567" and normalize_phone("12") is None

# --- ish kuni hisobi: 10:00-20:00, kech chiqish
cin = datetime(2026,11,26,10,3); cout = datetime(2026,11,26,20,40)
total = minutes_between(cin, cout); ded = break_deduction(25, 15)
worked = total - ded; ot = minutes_between(datetime(2026,11,26,20,0), cout)
assert (total, worked, ot) == (637, 627, 40), (total, worked, ot)

# --- Mock Google Sheets backend
from services.google_sheets import MockBackend
from pathlib import Path
async def mock_test():
    with tempfile.TemporaryDirectory() as tmp:
        be = MockBackend(Path(tmp)); h = ["Kalit","Xodim","Daq"]
        await be.upsert_row("btp_1", "DAVOMAT", h, ["shift:1","Ali",5])
        await be.upsert_row("btp_1", "DAVOMAT", h, ["shift:2","Vali",7])
        await be.upsert_row("btp_1", "DAVOMAT", h, ["shift:1","Ali",9])      # yangilanadi, dublikat emas
        await be.upsert_rows("btp_1", "OYLIK HISOBOT", h, [["2026-11|1","A",1],["2026-11|2","B",2]])
        await be.upsert_rows("btp_1", "OYLIK HISOBOT", h, [["2026-11|1","A",3]])
        await be.replace_sheet("btp_1", "ISH JADVALI", h, [["x","y","z"]])
        rows = list(csv.reader(open(Path(tmp)/"btp_1"/"DAVOMAT.csv", encoding="utf-8-sig")))
        assert rows == [h, ["shift:1","Ali","9"], ["shift:2","Vali","7"]], rows
        m = list(csv.reader(open(Path(tmp)/"btp_1"/"OYLIK_HISOBOT.csv", encoding="utf-8-sig")))
        assert m == [h, ["2026-11|1","A","3"], ["2026-11|2","B","2"]], m
asyncio.run(mock_test())
print("ALL LOGIC TESTS PASSED")
