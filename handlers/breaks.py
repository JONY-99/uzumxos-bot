"""Tanaffus: so'rov, admin tasdig'i, boshlash (taymer) va qaytish."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Employee
from keyboards import admin as admin_kb
from keyboards import employee as emp_kb
from handlers.employee import ensure_active
from services import break_service
from services.settings_service import load_settings
from utils.i18n import t, variants
from handlers.helpers import can_access
from utils.notify import notify_btp_admins, notify_employee, safe_edit
from utils.security import IsStaff, esc
from utils.time_utils import fmt_time, minutes_between, now_local

router = Router(name="breaks")


# ------------------------------------------------------------- xodim tomoni
@router.message(F.text.in_(variants("btn_break")))
async def btn_break(message: Message, session: AsyncSession, employee: Employee | None, lang: str, bot: Bot):
    if not await ensure_active(message, employee, lang):
        return
    shift = await q.get_open_shift(session, employee.id)
    if not shift:
        await message.answer(t(lang, "no_open_shift"))
        return
    st = await load_settings(session)
    now = now_local()
    el = await break_service.eligibility(session, shift, st, now)

    if el.code == "pending":
        await message.answer(t(lang, "break_wait_admin"))
    elif el.code == "approved":
        await message.answer(t(lang, "break_approved_press"), reply_markup=emp_kb.break_go_kb(lang, el.current.id))
    elif el.code == "active":
        left = max(0, st.break_norm - minutes_between(el.current.started_at, now))
        await message.answer(t(lang, "break_active_hint", since=fmt_time(el.current.started_at), left=left),
                             reply_markup=emp_kb.break_back_kb(lang, el.current.id))
    elif el.code == "too_early":
        await message.answer(t(lang, "break_too_early", mins=el.remaining_min,
                               hours=round(st.break_interval_min / 60, 1)))
    else:
        brk = await break_service.request_break(session, employee, shift, now)
        await message.answer(t(lang, "break_requested"))
        await notify_btp_admins(bot, session, employee.btp_id, "admin_break_request",
                                markup_fn=lambda l: admin_kb.break_decision_kb(l, brk.id),
                                name=esc(employee.full_name),
                                btp=esc(employee.btp.name if employee.btp else "—"), time=fmt_time(now))


@router.callback_query(F.data.startswith("brk_go:"))
async def brk_go(cb: CallbackQuery, session: AsyncSession, employee: Employee | None, lang: str):
    brk = await q.get_break(session, int(cb.data.split(":")[1]))
    if employee is None or brk is None or brk.employee_id != employee.id:
        await cb.answer()
        return
    st = await load_settings(session)
    now = now_local()
    if not await break_service.start_break(session, brk, now):
        await cb.answer(t(lang, "break_not_available"), show_alert=True)
        return
    await safe_edit(cb.message, t(lang, "break_started", time=fmt_time(now), norm=st.break_norm),
                    emp_kb.break_back_kb(lang, brk.id))
    await cb.answer()


@router.callback_query(F.data.startswith("brk_back:"))
async def brk_back(cb: CallbackQuery, session: AsyncSession, employee: Employee | None, lang: str):
    brk = await q.get_break(session, int(cb.data.split(":")[1]))
    if employee is None or brk is None or brk.employee_id != employee.id or brk.status != "active":
        await cb.answer(t(lang, "break_not_available"), show_alert=True)
        return
    employee.pending_action = "break_return"
    await cb.message.answer(t(lang, "send_photo_break"), reply_markup=emp_kb.cancel_photo_kb(lang))
    await cb.answer()


# ------------------------------------------------------------- admin tomoni
@router.callback_query(IsStaff(), F.data.startswith(("brk_ok:", "brk_no:")))
async def admin_decide(cb: CallbackQuery, session: AsyncSession, lang: str, bot: Bot, scope):
    action, raw_id = cb.data.split(":")
    brk = await q.get_break(session, int(raw_id))
    if brk is None or not can_access(scope, brk.employee.btp_id):
        await cb.answer()
        return
    approve = action == "brk_ok"
    ok = await break_service.decide(session, brk, approve, cb.from_user.id, now_local())
    if not ok:
        await cb.answer(t(lang, "already_handled"), show_alert=True)
        return
    verdict = t(lang, "verdict_allowed" if approve else "verdict_denied")
    await safe_edit(cb.message, f"{cb.message.html_text}\n\n{verdict}")
    emp = brk.employee
    if approve:
        await notify_employee(bot, emp, "break_approved_press", emp_kb.break_go_kb(emp.language, brk.id))
    else:
        await notify_employee(bot, emp, "break_rejected")
    await cb.answer()
