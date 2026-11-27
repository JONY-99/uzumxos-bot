"""PostgreSQL -> Google Sheets sinxronizatsiyasi (navbat orqali, asosiy ish to'xtamaydi)."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from database import queries as q
from database.database import session_factory
from database.models import AuditLog, Break, Employee, Shift, SyncItem
from services.google_sheets import NotConfigured, get_backend
from services.report_service import build_report
from services.schedule_service import upcoming
from services.settings_service import employee_hours, load_settings
from utils.time_utils import fmt_date, fmt_dt, fmt_hm, fmt_time, month_bounds, now_local

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 8

SHEET_EMP, SHEET_ATT, SHEET_BRK = "XODIMLAR", "DAVOMAT", "TANAFFUSLAR"
SHEET_MONTH, SHEET_SCHED, SHEET_AUDIT = "OYLIK HISOBOT", "ISH JADVALI", "ADMIN TARIXI"

H_EMP = ["Kalit", "F.I.Sh.", "Telefon", "Telegram ID", "Holat", "Ish boshlanishi", "Ish tugashi",
         "Kechikish imtiyozi (daq)", "Grafik boshlanishi", "Birinchi kun"]
H_ATT = ["Kalit", "Sana", "Xodim", "Telegram ID", "Kelgan", "Ketgan", "Kechikish (daq)",
         "Tanaffus ayirmasi (daq)", "Ortiqcha (daq)", "Ishlagan (soat:daq)", "Holat", "Qo'lda tuzatilgan",
         "Kassa", "Kassa izohi"]
H_BRK = ["Kalit", "Sana", "Xodim", "So'ralgan", "Boshlangan", "Qaytgan", "Davomiyligi (daq)",
         "Ayrilgan (daq)", "Holat"]
H_MONTH = ["Kalit", "Oy", "Xodim", "Rejadagi kunlar", "Kelgan", "Kelmagan", "Kechikishlar soni",
           "Jami kechikish (daq)", "Tanaffus ayirmasi (daq)", "Ortiqcha (soat:daq)",
           "Ishlagan (soat:daq)", "Tanaffuslar soni"]
H_AUDIT = ["Kalit", "Vaqt", "Aktor (Telegram ID)", "Amal", "Obyekt", "Tafsilot"]

STATUS_UZ = {"pending": "Kutilmoqda", "approved": "Tasdiqlangan", "rejected": "Rad etilgan",
             "blocked": "Bloklangan", "active": "Tanaffusda", "finished": "Tugagan",
             "cancelled": "Bekor qilingan", "open": "Ochiq", "closed": "Yopilgan"}


async def _process(session: AsyncSession, item: SyncItem) -> None:
    btp = await q.get_btp(session, item.btp_id)
    if btp is None:
        return
    if config.sheets_mode == "live" and not btp.spreadsheet_id:
        raise NotConfigured("Spreadsheet ID kiritilmagan")
    book = btp.spreadsheet_id or f"btp_{btp.id}_{btp.name}"
    be = get_backend()
    st = await load_settings(session)

    if item.kind == "employee":
        e = await session.get(Employee, item.ref_id)
        if not e:
            return
        s, en, g = employee_hours(e, st)
        start = e.schedule_start or st.schedule_anchor
        await be.upsert_row(book, SHEET_EMP, H_EMP, [
            f"emp:{e.id}", e.full_name, e.phone, e.telegram_id, STATUS_UZ.get(e.status, e.status),
            fmt_time(s), fmt_time(en), g, fmt_date(start),
            "Ish" if (e.schedule_first_state if e.schedule_start else st.schedule_first_state) == "work" else "Dam"])

    elif item.kind == "shift":
        sh = await session.get(Shift, item.ref_id)
        if not sh:  # admin o'chirgan smena: qator jadvalda belgilab qo'yiladi
            await be.upsert_row(book, SHEET_ATT, H_ATT,
                                [f"shift:{item.ref_id}", "—", "(o'chirilgan / удалено)"] + [""] * 11)
            return
        await be.upsert_row(book, SHEET_ATT, H_ATT, [
            f"shift:{sh.id}", fmt_date(sh.work_date), sh.employee.full_name, sh.employee.telegram_id,
            fmt_time(sh.check_in), fmt_time(sh.check_out), sh.late_minutes, sh.break_deduction,
            sh.overtime_minutes, fmt_hm(sh.worked_minutes) if sh.check_out else "",
            STATUS_UZ.get(sh.status, sh.status), "ha" if sh.corrected else "",
            "" if sh.cash_ok is None else ("to'g'ri" if sh.cash_ok else "MUAMMO"), sh.cash_comment or ""])

    elif item.kind == "break":
        b = await session.get(Break, item.ref_id)
        if not b:
            return
        await be.upsert_row(book, SHEET_BRK, H_BRK, [
            f"break:{b.id}", fmt_date(b.shift.work_date), b.employee.full_name, fmt_time(b.requested_at),
            fmt_time(b.started_at), fmt_time(b.ended_at), b.duration_minutes, b.deduction_minutes,
            STATUS_UZ.get(b.status, b.status)])

    elif item.kind == "audit":
        a = await session.get(AuditLog, item.ref_id)
        if not a:
            return
        try:
            details = ", ".join(f"{k}={v}" for k, v in json.loads(a.details or "{}").items())
        except ValueError:
            details = a.details
        await be.upsert_row(book, SHEET_AUDIT, H_AUDIT, [
            f"audit:{a.id}", fmt_dt(a.created_at), a.actor_id or "tizim", a.action,
            f"{a.entity}#{a.entity_id}" if a.entity_id else a.entity, details])

    elif item.kind == "monthly":
        ym = item.extra or now_local().strftime("%Y-%m")
        year, month = int(ym[:4]), int(ym[5:7])
        first, last = month_bounds(year, month)
        report = await build_report(session, first, last, st, now_local(), btp_id=btp.id)
        rows = [[f"{ym}|{s.employee.id}", ym, s.employee.full_name, s.scheduled_days, s.came,
                 s.absent, s.late_count, s.late_minutes, s.break_deduction, fmt_hm(s.overtime),
                 fmt_hm(s.worked), s.breaks] for s in report.summaries]
        if rows:  # oldingi oylar saqlanadi, faqat shu oy qatorlari yangilanadi
            await be.upsert_rows(book, SHEET_MONTH, H_MONTH, rows)

    elif item.kind == "schedule":
        today = now_local().date()
        emps = await q.list_employees(session, ("approved",), btp.id)
        days = [today + timedelta(days=i) for i in range(14)]
        header = ["Xodim"] + [d.strftime("%d.%m") for d in days]
        overrides = await q.get_overrides(session, today, today + timedelta(days=13))
        rows = [[e.full_name] + ["Ish" if w else "Dam" for _, w in upcoming(e, st, today, 14, overrides)]
                for e in emps]
        await be.replace_sheet(book, SHEET_SCHED, header, rows)


async def process_queue(limit: int = 40) -> int:
    """Navbatdagi yozuvlarni yuboradi. Xatolik bo'lsa keyinroq qayta uriniladi."""
    if config.sheets_mode == "off":
        return 0
    async with session_factory() as s:
        ids = (await s.execute(
            select(SyncItem.id).where(SyncItem.status == "pending",
                                      SyncItem.next_try_at <= now_local())
            .order_by(SyncItem.id).limit(limit))).scalars().all()
    done = 0
    for item_id in ids:
        async with session_factory() as s:
            item = await s.get(SyncItem, item_id)
            if item is None or item.status != "pending":
                continue
            try:
                await _process(s, item)
                item.status = "done"
                done += 1
            except NotConfigured as exc:
                item.last_error = str(exc)
                item.next_try_at = now_local() + timedelta(minutes=10)
            except Exception as exc:  # noqa: BLE001 — Google xatolari botni to'xtatmasligi kerak
                item.attempts += 1
                item.last_error = f"{type(exc).__name__}: {exc}"[:1000]
                delay = min(2 ** item.attempts, 60)
                item.next_try_at = now_local() + timedelta(minutes=delay)
                if item.attempts >= MAX_ATTEMPTS:
                    item.status = "failed"
                log.warning("Sheets sync xatosi (item=%s, urinish=%s): %s", item.id, item.attempts, exc)
            await s.commit()
    return done


async def enqueue_full_resync(session: AsyncSession, btp_id: int) -> None:
    """BTP bo'yicha joriy oy ma'lumotlarini to'liq qayta yuborish."""
    st = await load_settings(session)
    today = now_local().date()
    first, last = month_bounds(today.year, today.month)
    for e in await q.list_employees(session, ("approved", "blocked"), btp_id):
        await q.enqueue_sync(session, btp_id, "employee", e.id)
    for sh in await q.get_shifts(session, first, last, btp_id):
        await q.enqueue_sync(session, btp_id, "shift", sh.id)
    for b in await q.get_breaks(session, first, last, btp_id):
        await q.enqueue_sync(session, btp_id, "break", b.id)
    await q.enqueue_sync(session, btp_id, "monthly", extra=today.strftime("%Y-%m"))
    await q.enqueue_sync(session, btp_id, "schedule")


async def pending_count(session: AsyncSession, btp_id: int | None = None) -> tuple[int, int]:
    """(kutilayotgan, muvaffaqiyatsiz) yozuvlar soni."""
    out = []
    for status in ("pending", "failed"):
        stmt = select(func.count(SyncItem.id)).where(SyncItem.status == status)
        if btp_id:
            stmt = stmt.where(SyncItem.btp_id == btp_id)
        out.append((await session.execute(stmt)).scalar_one())
    return out[0], out[1]
