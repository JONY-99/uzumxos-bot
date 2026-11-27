"""APScheduler vazifalari: eslatmalar, tanaffus nazorati, sinxronizatsiya, backup."""
from __future__ import annotations

import asyncio
import gzip
import logging
import shutil
import time as _time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import unquote, urlparse

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import config
from database import queries as q
from database.database import session_factory
from services import attendance_service
from services.schedule_service import works_on
from services.settings_service import employee_hours, load_settings
from services.sheets_sync import process_queue
from utils.i18n import t
from utils.notify import notify_btp_admins, notify_employee, safe_send
from utils.security import esc
from utils.time_utils import TZ, fmt_time, now_local, trunc_minute

log = logging.getLogger(__name__)


async def tick(bot: Bot) -> None:
    """Har daqiqada: ochiq qolgan smenalar, tanaffus me'yori va eslatmalar.
    Barcha holat bazada saqlanadi, shuning uchun bot qayta ishga tushganda hech narsa yo'qolmaydi."""
    try:
        await _tick(bot)
    except Exception:  # noqa: BLE001 — scheduler to'xtab qolmasligi kerak
        log.exception("tick xatosi")


async def _tick(bot: Bot) -> None:
    now = now_local()
    today = now.date()
    async with session_factory() as s:
        st = await load_settings(s)

        # 1) Oldingi kunlarda yopilmagan smenalar
        for shift in await attendance_service.close_stale_shifts(s, now, st):
            await notify_btp_admins(bot, s, shift.btp_id, "admin_auto_closed", name=esc(shift.employee.full_name),
                               date=shift.work_date.strftime("%d.%m.%Y"), out=fmt_time(shift.check_out))
        await s.commit()

        # 2) Tanaffus me'yoridan oshdi
        for brk in await q.get_overrun_breaks(s, now, st.break_norm):
            brk.overrun_notified = True
            await notify_employee(bot, brk.employee, "break_norm_over", norm=st.break_norm)
        await s.commit()

        # 3) Eslatmalar
        overrides = await q.get_overrides(s, today, today)
        for emp in await q.list_employees(s, ("approved",)):
            if emp.btp_id is None or not works_on(emp, st, today, overrides):
                continue
            start, end, grace = employee_hours(emp, st)
            start_dt, end_dt = datetime.combine(today, start), datetime.combine(today, end)
            shift = await q.get_shift_on(s, emp.id, today)
            moment = trunc_minute(now)

            if shift is None:
                if start_dt - timedelta(minutes=10) <= moment < start_dt and await q.mark_reminder(s, emp.id, today, "pre_start"):
                    await notify_employee(bot, emp, "remind_pre_start", start=fmt_time(start))
                if start_dt + timedelta(minutes=grace) < moment < end_dt and await q.mark_reminder(s, emp.id, today, "no_checkin"):
                    await notify_employee(bot, emp, "remind_no_checkin", start=fmt_time(start))
                    await notify_btp_admins(bot, s, emp.btp_id, "admin_no_checkin", name=esc(emp.full_name),
                                       btp=esc(emp.btp.name if emp.btp else "—"), start=fmt_time(start))
            elif shift.status == "open":
                if end_dt - timedelta(minutes=10) <= moment < end_dt and await q.mark_reminder(s, emp.id, today, "pre_end"):
                    await notify_employee(bot, emp, "remind_pre_end", end=fmt_time(end))
                if moment >= end_dt + timedelta(minutes=30) and await q.mark_reminder(s, emp.id, today, "forgot_out"):
                    await notify_employee(bot, emp, "remind_forgot_out")
        await s.commit()


async def sync_job() -> None:
    try:
        await process_queue()
    except Exception:  # noqa: BLE001
        log.exception("Sheets sinxronizatsiya xatosi")


# ----------------------------------------------------------------- backup
def _prune(directory: Path, keep_days: int) -> None:
    cutoff = _time.time() - keep_days * 86400
    for f in directory.glob("uzum_btp_*"):
        if f.is_file() and f.stat().st_mtime < cutoff:
            f.unlink(missing_ok=True)


async def _pg_dump(url: str, target: Path) -> None:
    u = urlparse(url.replace("+asyncpg", ""))
    env = {"PGPASSWORD": unquote(u.password or ""), "PATH": "/usr/bin:/usr/local/bin:/bin"}
    proc = await asyncio.create_subprocess_exec(
        "pg_dump", "-h", u.hostname or "localhost", "-p", str(u.port or 5432),
        "-U", unquote(u.username or "postgres"), "-d", (u.path or "/").lstrip("/"), "--no-owner",
        env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, err = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(err.decode(errors="replace")[:500])
    with gzip.open(target, "wb") as f:
        f.write(out)


async def backup_job(bot: Bot | None = None) -> None:
    """Har kuni avtomatik zaxira nusxa (PostgreSQL: pg_dump, SQLite: fayl nusxasi)."""
    config.backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = now_local().strftime("%Y%m%d_%H%M")
    try:
        if config.database_url.startswith("sqlite"):
            src = Path(urlparse(config.database_url).path.lstrip("/"))
            shutil.copy2(src, config.backup_dir / f"uzum_btp_{stamp}.db")
        else:
            await _pg_dump(config.database_url, config.backup_dir / f"uzum_btp_{stamp}.sql.gz")
        _prune(config.backup_dir, config.backup_keep_days)
        log.info("Backup tayyor: %s", stamp)
    except Exception as exc:  # noqa: BLE001
        log.exception("Backup xatosi")
        if bot:
            await safe_send(bot, config.admin_id, f"⚠️ Backup xatosi / Ошибка бэкапа:\n<code>{esc(str(exc))}</code>")


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    sched = AsyncIOScheduler(timezone=TZ)
    sched.add_job(tick, "interval", minutes=1, args=[bot], id="tick", max_instances=1, coalesce=True)
    sched.add_job(sync_job, "interval", seconds=30, id="sheets_sync", max_instances=1, coalesce=True)
    sched.add_job(backup_job, "cron", hour=3, minute=30, args=[bot], id="backup", max_instances=1)
    return sched
