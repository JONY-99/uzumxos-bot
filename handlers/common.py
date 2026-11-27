"""/start, ro'yxatdan o'tish, til tanlash, umumiy tugmalar."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Employee
from keyboards import admin as admin_kb
from keyboards import employee as emp_kb
from utils.i18n import LANGS, t, variants
from utils.notify import notify_admin
from utils.security import esc, normalize_phone

router = Router(name="common")


class Reg(StatesGroup):
    name = State()
    phone = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, employee: Employee | None, admin: bool,
                    staff: bool, lang: str, lang_chosen: bool):
    await state.clear()
    if staff:
        if not lang_chosen:  # til faqat boshida so'raladi, keyin Sozlamalardan o'zgartiriladi
            await message.answer(t("uz", "choose_language"), reply_markup=emp_kb.lang_kb("setlang"))
            return
        await message.answer(t(lang, "admin_welcome" if admin else "btp_welcome"),
                             reply_markup=admin_kb.main_menu(lang, "super" if admin else "btp"))
        return
    if employee is None:
        await message.answer(t("uz", "choose_language"), reply_markup=emp_kb.lang_kb("reglang"))
        return
    key = {"pending": "reg_pending", "rejected": "reg_rejected", "blocked": "blocked"}.get(employee.status)
    if key:
        await message.answer(t(lang, key))
    else:
        await message.answer(t(lang, "welcome", name=esc(employee.full_name)),
                             reply_markup=emp_kb.main_menu(lang))


# ----------------------------------------------------------------- ro'yxatdan o'tish
@router.callback_query(F.data.startswith("reglang:"))
async def reg_language(cb: CallbackQuery, state: FSMContext, employee: Employee | None, staff: bool):
    code = cb.data.split(":", 1)[1]
    if staff or employee is not None or code not in LANGS:
        await cb.answer()
        return
    await state.clear()
    await state.update_data(language=code)
    await state.set_state(Reg.name)
    await cb.message.answer(t(code, "ask_name"), reply_markup=ReplyKeyboardRemove())
    await cb.answer()


@router.message(Reg.name, F.text)
async def reg_name(message: Message, state: FSMContext):
    lang = (await state.get_data()).get("language", "uz")
    name = " ".join(message.text.split())
    if len(name) < 5 or len(name) > 120 or " " not in name:
        await message.answer(t(lang, "bad_name"))
        return
    await state.update_data(full_name=name)
    await state.set_state(Reg.phone)
    await message.answer(t(lang, "ask_phone"), reply_markup=emp_kb.phone_kb(lang))


@router.message(Reg.phone)
async def reg_phone(message: Message, state: FSMContext, session: AsyncSession, bot: Bot):
    data = await state.get_data()
    lang = data.get("language", "uz")
    raw = message.contact.phone_number if message.contact else (message.text or "")
    phone = normalize_phone(raw)
    if not phone:
        await message.answer(t(lang, "bad_phone"))
        return
    if await q.get_employee_by_tg(session, message.from_user.id):
        await state.clear()
        return
    emp = Employee(telegram_id=message.from_user.id, full_name=data["full_name"], phone=phone,
                   language=lang, status="pending")
    session.add(emp)
    await session.flush()
    await q.add_audit(session, message.from_user.id, "register", "employee", emp.id, None,
                      name=emp.full_name)
    await state.clear()
    await message.answer(t(lang, "reg_sent"), reply_markup=ReplyKeyboardRemove())
    alang = await q.get_admin_lang(session)
    await notify_admin(bot, session, "new_employee", admin_kb.approval_kb(alang, emp.id),
                       name=esc(emp.full_name), phone=esc(emp.phone), tg=emp.telegram_id)


# ----------------------------------------------------------------- til (faqat Sozlamalardan)
@router.message(F.text.in_(variants("btn_settings")))
async def settings_open(message: Message, state: FSMContext, employee: Employee | None, btp_admin: bool, lang: str):
    await state.clear()
    if employee is None and not btp_admin:
        return
    await message.answer(t(lang, "settings_title"), reply_markup=emp_kb.settings_kb(lang))


@router.callback_query(F.data == "lang_open")
async def lang_open(cb: CallbackQuery, lang: str):
    await cb.message.answer(t(lang, "choose_language"), reply_markup=emp_kb.lang_kb("setlang", back_lang=lang))
    await cb.answer()


@router.callback_query(F.data.startswith("setlang:"))
async def set_lang(cb: CallbackQuery, session: AsyncSession, employee: Employee | None, admin: bool,
                   btp_admin: bool):
    code = cb.data.split(":", 1)[1]
    if code not in LANGS:
        await cb.answer()
        return
    if admin:
        await q.set_setting(session, "admin_lang", code)
        markup = admin_kb.main_menu(code, "super")
    elif btp_admin:
        for row in await q.get_btp_admin_rows(session, cb.from_user.id):
            row.language = code
        markup = admin_kb.main_menu(code, "btp")
    elif employee is not None:
        employee.language = code
        markup = emp_kb.main_menu(code) if employee.status == "approved" else None
    else:
        await cb.answer()
        return
    try:
        await cb.message.delete()
    except TelegramAPIError:
        pass
    await cb.message.answer(t(code, "language_set"), reply_markup=markup)
    await cb.answer()


# ----------------------------------------------------------------- umumiy "Orqaga"
@router.callback_query(F.data == "close")
async def close_message(cb: CallbackQuery):
    try:
        await cb.message.delete()
    except TelegramAPIError:
        pass
    await cb.answer()


@router.callback_query(F.data == "fsm_cancel")
async def fsm_cancel(cb: CallbackQuery, state: FSMContext, lang: str):
    await state.clear()
    try:
        await cb.message.delete()
    except TelegramAPIError:
        pass
    await cb.answer(t(lang, "cancelled"))
