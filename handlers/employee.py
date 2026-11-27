"""Xodim menyusi: ishga keldim/ketdim (kassa savoli bilan), hisobot, jadval, javob so'rash."""
from __future__ import annotations

import json
from datetime import date, timedelta

from aiogram import Bot, F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Employee, LeaveRequest
from keyboards import admin as admin_kb
from keyboards import employee as emp_kb
from services import attendance_service
from services.report_service import build_report, format_employee_text
from services.schedule_service import upcoming
from services.settings_service import employee_hours, load_settings
from utils.i18n import t, variants
from utils.notify import notify_btp_admins, safe_edit
from utils.security import esc
from utils.time_utils import fmt_date, fmt_time, month_bounds, now_local, parse_date, today_local

router = Router(name="employee")

PENDING_TEXT = {"checkout_comment", "leave_date", "leave_comment"}


class HasPendingText(BaseFilter):
    """Xodim matnli javob kutilayotgan bosqichda (kassa izohi, javob sanasi/izohi)."""

    async def __call__(self, message: Message, employee: Employee | None = None) -> bool:
        return bool(employee and employee.status == "approved" and employee.pending_action in PENDING_TEXT)


def _data(employee: Employee) -> dict:
    try:
        return json.loads(employee.pending_data or "{}")
    except ValueError:
        return {}


def _set(employee: Employee, action: str | None, **data) -> None:
    employee.pending_action = action
    employee.pending_data = json.dumps(data, ensure_ascii=False) if data else None


async def ensure_active(message: Message, employee: Employee | None, lang: str) -> bool:
    """Faqat tasdiqlangan va BTPga biriktirilgan xodim ishlay oladi."""
    if employee is None:
        await message.answer(t(lang, "not_registered"))
        return False
    key = {"pending": "reg_pending", "rejected": "reg_rejected", "blocked": "blocked"}.get(employee.status)
    if key:
        await message.answer(t(lang, key))
        return False
    if employee.btp_id is None:
        await message.answer(t(lang, "no_btp"))
        return False
    _set(employee, None)  # yangi tugma — oldingi kutilayotgan bosqich bekor
    return True


# ----------------------------------------------------------------- ishga keldim
@router.message(F.text.in_(variants("btn_checkin")))
async def btn_checkin(message: Message, session: AsyncSession, employee: Employee | None, lang: str):
    if not await ensure_active(message, employee, lang):
        return
    st = await load_settings(session)
    res = await attendance_service.precheck_in(session, employee, st, now_local())
    if res.code == "already":
        await message.answer(t(lang, "checkin_already", time=fmt_time(res.shift.check_in)))
        return
    employee.pending_action = "checkin"  # dam kuni yoki ish kuni — farqi yo'q
    await message.answer(t(lang, "send_photo_checkin"), reply_markup=emp_kb.cancel_photo_kb(lang))


# ----------------------------------------------------------------- ishdan ketdim (kassa savoli)
@router.message(F.text.in_(variants("btn_checkout")))
async def btn_checkout(message: Message, session: AsyncSession, employee: Employee | None, lang: str):
    if not await ensure_active(message, employee, lang):
        return
    shift = await q.get_open_shift(session, employee.id)
    if not shift:
        await message.answer(t(lang, "no_open_shift"))
        return
    cur = await q.get_current_break(session, shift.id)
    if cur and cur.status == "active":
        await message.answer(t(lang, "checkout_break_active"))
        return
    await message.answer(t(lang, "cash_question"), reply_markup=emp_kb.cash_kb(lang))


@router.callback_query(F.data.in_({"cash:yes", "cash:no"}))
async def cash_answer(cb: CallbackQuery, session: AsyncSession, employee: Employee | None, lang: str):
    if employee is None or employee.status != "approved":
        await cb.answer()
        return
    if not await q.get_open_shift(session, employee.id):
        await cb.answer(t(lang, "no_open_shift"), show_alert=True)
        return
    ok = cb.data.endswith("yes")
    _set(employee, "checkout_comment", cash_ok=ok)
    await safe_edit(cb.message, t(lang, "cash_ask_ok" if ok else "cash_ask_bad"), emp_kb.cancel_photo_kb(lang))
    await cb.answer()


# ----------------------------------------------------------------- hisobot va jadval
@router.message(F.text.in_(variants("btn_report")))
async def btn_report(message: Message, session: AsyncSession, employee: Employee | None, lang: str):
    if not await ensure_active(message, employee, lang):
        return
    st = await load_settings(session)
    now = now_local()
    first, last = month_bounds(now.year, now.month)
    report = await build_report(session, first, last, st, now, emp_id=employee.id)
    text = format_employee_text(report, lang)
    shift = await q.get_shift_on(session, employee.id, now.date())
    if shift:
        text += "\n\n" + t(lang, "today_status", cin=fmt_time(shift.check_in),
                           cout=fmt_time(shift.check_out), late=shift.late_minutes)
    await message.answer(text)


@router.message(F.text.in_(variants("btn_schedule")))
async def btn_schedule(message: Message, session: AsyncSession, employee: Employee | None, lang: str):
    if not await ensure_active(message, employee, lang):
        return
    st = await load_settings(session)
    today = today_local()
    overrides = await q.get_overrides(session, today, today + timedelta(days=14), [employee.id])
    weekdays = t(lang, "weekdays").split(",")
    start, end, grace = employee_hours(employee, st)
    lines = [t(lang, "schedule_head", start=fmt_time(start), end=fmt_time(end), grace=grace), ""]
    for d, works in upcoming(employee, st, today, 14, overrides):
        mark = t(lang, "state_work") if works else t(lang, "state_off")
        lines.append(f"{fmt_date(d)} ({weekdays[d.weekday()]}) — {mark}{' ◀' if d == today else ''}")
    await message.answer("\n".join(lines))


# ----------------------------------------------------------------- javob so'rash
@router.message(F.text.in_(variants("btn_leave")))
async def btn_leave(message: Message, employee: Employee | None, lang: str):
    if not await ensure_active(message, employee, lang):
        return
    _set(employee, "leave_date")
    await message.answer(t(lang, "leave_ask_date"), reply_markup=emp_kb.cancel_photo_kb(lang))


@router.message(HasPendingText(), F.text)
async def pending_text(message: Message, session: AsyncSession, employee: Employee, lang: str, bot: Bot):
    action, data = employee.pending_action, _data(employee)
    text = message.text.strip()

    if action == "checkout_comment":
        if len(text) < (1 if data.get("cash_ok") else 5):
            await message.answer(t(lang, "comment_short"))
            return
        data["comment"] = text[:500]
        _set(employee, "checkout", **data)
        await message.answer(t(lang, "send_photo_checkout"), reply_markup=emp_kb.cancel_photo_kb(lang))

    elif action == "leave_date":
        try:
            day = parse_date(text)
        except ValueError:
            await message.answer(t(lang, "bad_date"))
            return
        if day < today_local():
            await message.answer(t(lang, "leave_past_date"))
            return
        if await q.has_active_leave(session, employee.id, day):
            await message.answer(t(lang, "leave_duplicate"))
            return
        _set(employee, "leave_comment", date=day.isoformat())
        await message.answer(t(lang, "leave_ask_comment", date=fmt_date(day)), reply_markup=emp_kb.cancel_photo_kb(lang))

    elif action == "leave_comment":
        if len(text) < 3:
            await message.answer(t(lang, "comment_short"))
            return
        day = date.fromisoformat(data["date"])
        leave = LeaveRequest(employee=employee, btp_id=employee.btp_id, day=day, comment=text[:500], status="pending")
        session.add(leave)
        await session.flush()
        await q.add_audit(session, employee.telegram_id, "leave_request", "leave", leave.id, employee.btp_id,
                          employee=employee.full_name, day=day, comment=leave.comment)
        _set(employee, None)
        await message.answer(t(lang, "leave_sent", date=fmt_date(day)))
        await notify_btp_admins(bot, session, employee.btp_id, "admin_leave_request",
                                markup_fn=lambda l: admin_kb.leave_decision_kb(l, leave.id),
                                name=esc(employee.full_name), btp=esc(employee.btp.name if employee.btp else "—"),
                                date=fmt_date(day), comment=esc(leave.comment))
