"""Surat qabul qilish: ishga kelish, ishdan ketish, tanaffusdan qaytish. Adminlarga xabar yuborish."""
from __future__ import annotations

import json

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Employee
from services import attendance_service, break_service
from services.settings_service import load_settings
from utils.i18n import t
from utils.notify import notify_btp_admins
from utils.security import esc
from utils.time_utils import fmt_date, fmt_hm, fmt_time, now_local

router = Router(name="attendance")


@router.callback_query(F.data == "pa_cancel")
async def cancel_pending(cb: CallbackQuery, employee: Employee | None, lang: str):
    """«Orqaga» — kutilayotgan surat/matn bosqichini bekor qiladi."""
    if employee is not None:
        employee.pending_action = None
        employee.pending_data = None
    try:
        await cb.message.delete()
    except TelegramAPIError:
        pass
    await cb.answer(t(lang, "cancelled"))


@router.message(F.photo)
async def on_photo(message: Message, session: AsyncSession, employee: Employee | None, lang: str, bot: Bot):
    if employee is None or employee.status != "approved":
        return
    action = employee.pending_action
    if action not in ("checkin", "checkout", "break_return"):
        await message.answer(t(lang, "need_text") if action else t(lang, "no_pending_photo"))
        return
    file_id = message.photo[-1].file_id
    st = await load_settings(session)
    now = now_local()
    name = esc(employee.full_name)

    if action == "checkin":
        res = await attendance_service.check_in(session, employee, st, now, file_id)
        if res.code == "already":
            await message.answer(t(lang, "checkin_already", time=fmt_time(res.shift.check_in)))
        else:
            late = res.extra["late"]
            await message.answer(t(lang, "checkin_late", time=fmt_time(now), late=late) if late
                                 else t(lang, "checkin_ok", time=fmt_time(now)))
            info = dict(name=name, date=fmt_date(now.date()), time=fmt_time(now))
            if late:
                info["late"] = late
            await notify_btp_admins(bot, session, employee.btp_id,
                                    "admin_checkin_late" if late else "admin_checkin", photo=file_id, **info)

    elif action == "checkout":
        try:
            data = json.loads(employee.pending_data or "{}")
        except ValueError:
            data = {}
        cash_ok, comment = data.get("cash_ok"), data.get("comment")
        res = await attendance_service.check_out(session, employee, st, now, file_id, cash_ok, comment)
        if res.code == "no_shift":
            await message.answer(t(lang, "no_open_shift"))
        elif res.code == "break_active":
            await message.answer(t(lang, "checkout_break_active"))
        else:
            s = res.shift
            await message.answer(t(lang, "checkout_ok", time=fmt_time(now), worked=fmt_hm(s.worked_minutes),
                                   ot=fmt_hm(s.overtime_minutes), ded=s.break_deduction))
            await notify_btp_admins(bot, session, employee.btp_id,
                                    "admin_checkout_bad" if cash_ok is False else "admin_checkout_ok",
                                    photo=file_id, name=name, date=fmt_date(s.work_date), time=fmt_time(now),
                                    worked=fmt_hm(s.worked_minutes), comment=esc((comment or "—")[:400]))

    elif action == "break_return":
        shift = await q.get_open_shift(session, employee.id)
        brk = await q.get_current_break(session, shift.id) if shift else None
        if brk is None or brk.status != "active":
            await message.answer(t(lang, "no_active_break"))
        else:
            await break_service.finish_break(session, brk, file_id, now, st)
            key = "break_back_over" if brk.deduction_minutes > 0 else "break_back_ok"
            await message.answer(t(lang, key, dur=brk.duration_minutes, norm=st.break_norm,
                                   ded=brk.deduction_minutes))
            if brk.deduction_minutes > 0:
                await notify_btp_admins(bot, session, employee.btp_id, "admin_break_over", name=name,
                                        dur=brk.duration_minutes, ded=brk.deduction_minutes)
    employee.pending_action = None
    employee.pending_data = None
