"""Superadmin: xodimlarni tasdiqlash, BTP, BTP adminlar, umumiy sozlamalar, Google Sheets."""
from __future__ import annotations

import re

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from database import queries as q
from database.models import Btp, BtpAdmin
from keyboards import admin as kb
from keyboards import employee as emp_kb
from handlers.helpers import emp_card, touch_employee
from services.settings_service import EDITABLE, load_settings, validate_setting
from services.sheets_sync import enqueue_full_resync, pending_count
from utils.i18n import t, variants
from utils.notify import notify_employee, safe_edit, safe_send
from utils.security import IsAdmin, esc, is_admin
from utils.time_utils import fmt_date, fmt_time, now_local

router = Router(name="superadmin")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


class BtpForm(StatesGroup):
    name = State()
    sheet = State()


class BtpSheet(StatesGroup):
    value = State()


class SettingEdit(StatesGroup):
    value = State()


class BtpAdminForm(StatesGroup):
    tg_id = State()
    name = State()
    btp = State()


# ------------------------------------------------------------------ xodimlarni tasdiqlash
@router.message(F.text.in_(variants("a_btn_pending")))
async def pending_list(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    await state.clear()
    emps = await q.list_employees(session, ("pending",))
    if not emps:
        await message.answer(t(lang, "no_pending"))
        return
    for e in emps:
        await message.answer(t(lang, "new_employee", name=esc(e.full_name), phone=esc(e.phone), tg=e.telegram_id),
                             reply_markup=kb.approval_kb(lang, e.id))


@router.callback_query(F.data.startswith("ap:"))
async def approve_start(cb: CallbackQuery, session: AsyncSession, lang: str):
    emp = await q.get_employee(session, int(cb.data.split(":")[1]))
    if emp is None or emp.status != "pending":
        await cb.answer(t(lang, "already_handled"), show_alert=True)
        return
    btps = await q.list_btps(session, only_active=True)
    if not btps:
        await cb.answer(t(lang, "create_btp_first"), show_alert=True)
        return
    await safe_edit(cb.message, t(lang, "choose_btp_for", name=esc(emp.full_name)),
                    kb.btp_choice_kb(btps, f"apb:{emp.id}", back=f"apback:{emp.id}", lang=lang))
    await cb.answer()


@router.callback_query(F.data.startswith("apback:"))
async def approve_back(cb: CallbackQuery, session: AsyncSession, lang: str):
    emp = await q.get_employee(session, int(cb.data.split(":")[1]))
    if emp is None:
        await cb.answer()
        return
    await safe_edit(cb.message, t(lang, "new_employee", name=esc(emp.full_name), phone=esc(emp.phone), tg=emp.telegram_id),
                    kb.approval_kb(lang, emp.id))
    await cb.answer()


@router.callback_query(F.data.startswith("apb:"))
async def approve_finish(cb: CallbackQuery, session: AsyncSession, lang: str, bot: Bot):
    _, emp_id, btp_id = cb.data.split(":")
    emp, btp = await q.get_employee(session, int(emp_id)), await q.get_btp(session, int(btp_id))
    if emp is None or btp is None or emp.status != "pending":
        await cb.answer(t(lang, "already_handled"), show_alert=True)
        return
    emp.status, emp.btp, emp.approved_at = "approved", btp, now_local()
    await touch_employee(session, emp, cb.from_user.id, "approve", btp=btp.name)
    await q.enqueue_sync(session, btp.id, "monthly", extra=now_local().strftime("%Y-%m"))
    await safe_edit(cb.message, t(lang, "approved_done", name=esc(emp.full_name), btp=esc(btp.name)))
    await notify_employee(bot, emp, "approved_notice", emp_kb.main_menu(emp.language), btp=esc(btp.name))
    await cb.answer()


@router.callback_query(F.data.startswith("rj:"))
async def reject(cb: CallbackQuery, session: AsyncSession, lang: str, bot: Bot):
    emp = await q.get_employee(session, int(cb.data.split(":")[1]))
    if emp is None or emp.status != "pending":
        await cb.answer(t(lang, "already_handled"), show_alert=True)
        return
    emp.status = "rejected"
    await touch_employee(session, emp, cb.from_user.id, "reject")
    await safe_edit(cb.message, t(lang, "rejected_done", name=esc(emp.full_name)))
    await notify_employee(bot, emp, "reg_rejected")
    await cb.answer()


# ------------------------------------------------------------------ xodimga BTP biriktirish / bloklash
@router.callback_query(F.data.startswith("eb:"))
async def emp_btp_start(cb: CallbackQuery, session: AsyncSession, lang: str):
    btps = await q.list_btps(session, only_active=True)
    if not btps:
        await cb.answer(t(lang, "create_btp_first"), show_alert=True)
        return
    emp_id = cb.data.split(":")[1]
    await cb.message.answer(t(lang, "choose_btp"), reply_markup=kb.btp_choice_kb(btps, f"ebs:{emp_id}", back="close", lang=lang))
    await cb.answer()


@router.callback_query(F.data.startswith("ebs:"))
async def emp_btp_save(cb: CallbackQuery, session: AsyncSession, lang: str):
    _, emp_id, btp_id = cb.data.split(":")
    emp, btp = await q.get_employee(session, int(emp_id)), await q.get_btp(session, int(btp_id))
    if emp is None or btp is None:
        await cb.answer()
        return
    old = emp.btp
    emp.btp = btp
    if old and old.id != btp.id:
        await q.enqueue_sync(session, old.id, "schedule")
        await q.enqueue_sync(session, old.id, "monthly", extra=now_local().strftime("%Y-%m"))
    await touch_employee(session, emp, cb.from_user.id, "set_btp", old=old.name if old else "", new=btp.name)
    await q.enqueue_sync(session, btp.id, "monthly", extra=now_local().strftime("%Y-%m"))
    await safe_edit(cb.message, t(lang, "btp_assigned", name=esc(emp.full_name), btp=esc(btp.name)))
    await cb.answer()


@router.callback_query(F.data.startswith("ex:"))
async def emp_block_toggle(cb: CallbackQuery, session: AsyncSession, lang: str):
    emp = await q.get_employee(session, int(cb.data.split(":")[1]))
    if emp is None or emp.status not in ("approved", "blocked"):
        await cb.answer()
        return
    emp.status = "blocked" if emp.status == "approved" else "approved"
    await touch_employee(session, emp, cb.from_user.id, "block" if emp.status == "blocked" else "unblock")
    st = await load_settings(session)
    await safe_edit(cb.message, emp_card(emp, lang, st), kb.employee_detail_kb(lang, emp, True))
    await cb.answer(t(lang, "saved"))


# ------------------------------------------------------------------ BTP
@router.message(F.text.in_(variants("a_btn_btp")))
async def btp_menu(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    await state.clear()
    btps = await q.list_btps(session)
    await message.answer(t(lang, "btp_list" if btps else "btp_none"), reply_markup=kb.btp_list_kb(btps, lang))


@router.callback_query(F.data == "btps_back")
async def btp_back(cb: CallbackQuery, session: AsyncSession, lang: str):
    btps = await q.list_btps(session)
    await safe_edit(cb.message, t(lang, "btp_list" if btps else "btp_none"), kb.btp_list_kb(btps, lang))
    await cb.answer()


async def _btp_text(session: AsyncSession, btp: Btp, lang: str) -> str:
    admins = [a.full_name for a in await q.get_btp_admins_for_btp(session, btp.id)]
    return t(lang, "btp_card", name=esc(btp.name), sheet=esc(btp.spreadsheet_id) if btp.spreadsheet_id else "—",
             active=t(lang, "yes" if btp.is_active else "no"), count=await q.count_btp_employees(session, btp.id),
             admins=esc(", ".join(admins)) if admins else "—")


@router.callback_query(F.data.startswith("b:"))
async def btp_detail(cb: CallbackQuery, session: AsyncSession, lang: str):
    btp = await q.get_btp(session, int(cb.data.split(":")[1]))
    if btp is None:
        await cb.answer()
        return
    await safe_edit(cb.message, await _btp_text(session, btp, lang), kb.btp_detail_kb(lang, btp))
    await cb.answer()


@router.callback_query(F.data == "bn")
async def btp_new(cb: CallbackQuery, state: FSMContext, lang: str):
    await state.set_state(BtpForm.name)
    await cb.message.answer(t(lang, "ask_btp_name"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(BtpForm.name, F.text)
async def btp_new_name(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    name = " ".join(message.text.split())
    if not 2 <= len(name) <= 100:
        await message.answer(t(lang, "bad_value"))
        return
    if await q.get_btp_by_name(session, name):
        await message.answer(t(lang, "btp_exists"))
        return
    await state.update_data(name=name)
    await state.set_state(BtpForm.sheet)
    await message.answer(t(lang, "ask_sheet_id"), reply_markup=kb.cancel_kb(lang))


def _clean_sheet_id(text: str) -> str | None:
    text = text.strip()
    if text in ("-", "—"):
        return None
    m = re.search(r"/d/([A-Za-z0-9_-]+)", text)  # to'liq havola ham qabul qilinadi
    return m.group(1) if m else text


@router.message(BtpForm.sheet, F.text)
async def btp_new_sheet(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    data = await state.get_data()
    btp = Btp(name=data["name"], spreadsheet_id=_clean_sheet_id(message.text))
    session.add(btp)
    await session.flush()
    await q.add_audit(session, message.from_user.id, "btp_create", "btp", btp.id, btp.id, name=btp.name)
    await state.clear()
    await message.answer(t(lang, "btp_created", name=esc(btp.name)))


@router.callback_query(F.data.startswith("bs:"))
async def btp_sheet_start(cb: CallbackQuery, state: FSMContext, lang: str):
    await state.set_state(BtpSheet.value)
    await state.update_data(btp_id=int(cb.data.split(":")[1]))
    await cb.message.answer(t(lang, "ask_sheet_id"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(BtpSheet.value, F.text)
async def btp_sheet_save(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    btp = await q.get_btp(session, (await state.get_data())["btp_id"])
    if btp is None:
        await state.clear()
        return
    btp.spreadsheet_id = _clean_sheet_id(message.text)
    await q.add_audit(session, message.from_user.id, "btp_sheet", "btp", btp.id, btp.id,
                      spreadsheet=btp.spreadsheet_id or "")
    await enqueue_full_resync(session, btp.id)
    await state.clear()
    await message.answer(t(lang, "sheet_saved"))


@router.callback_query(F.data.startswith("bt:"))
async def btp_toggle(cb: CallbackQuery, session: AsyncSession, lang: str):
    btp = await q.get_btp(session, int(cb.data.split(":")[1]))
    if btp is None:
        await cb.answer()
        return
    btp.is_active = not btp.is_active
    await q.add_audit(session, cb.from_user.id, "btp_toggle", "btp", btp.id, btp.id, active=btp.is_active)
    await safe_edit(cb.message, await _btp_text(session, btp, lang), kb.btp_detail_kb(lang, btp))
    await cb.answer()


# ------------------------------------------------------------------ BTP adminlar (egalar)
async def _show_btp_admins(target: Message, session: AsyncSession, lang: str, edit: bool = False) -> None:
    rows = await q.list_btp_admins(session)
    text = t(lang, "btp_admins_list" if rows else "btp_admins_none")
    markup = kb.btp_admins_kb(rows, lang)
    if edit:
        await safe_edit(target, text, markup)
    else:
        await target.answer(text, reply_markup=markup)


@router.message(F.text.in_(variants("a_btn_btp_admins")))
async def btp_admins_menu(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    await state.clear()
    await _show_btp_admins(message, session, lang)


@router.callback_query(F.data.startswith("ba:"))
async def btp_admin_detail(cb: CallbackQuery, session: AsyncSession, lang: str):
    row = await q.get_btp_admin(session, int(cb.data.split(":")[1]))
    if row is None:
        await cb.answer()
        return
    await cb.message.answer(t(lang, "ba_card", name=esc(row.full_name), tg=row.telegram_id, btp=esc(row.btp.name)),
                            reply_markup=kb.btp_admin_detail_kb(lang, row.id))
    await cb.answer()


@router.callback_query(F.data.startswith("bad:"))
async def btp_admin_remove(cb: CallbackQuery, session: AsyncSession, lang: str):
    row = await q.get_btp_admin(session, int(cb.data.split(":")[1]))
    if row is None:
        await cb.answer()
        return
    info = dict(name=row.full_name, tg=row.telegram_id, btp=row.btp.name)
    btp_id = row.btp_id
    await session.delete(row)
    await q.add_audit(session, cb.from_user.id, "btp_admin_remove", "btp_admin", None, btp_id, **info)
    await safe_edit(cb.message, t(lang, "ba_removed"))
    await cb.answer()


@router.callback_query(F.data == "ban")
async def btp_admin_add(cb: CallbackQuery, state: FSMContext, lang: str):
    await state.set_state(BtpAdminForm.tg_id)
    await cb.message.answer(t(lang, "ask_ba_tg"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(BtpAdminForm.tg_id, F.text)
async def btp_admin_tg(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    raw = message.text.strip()
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer(t(lang, "bad_tg"))
        return
    tg = int(raw)
    if is_admin(tg):
        await message.answer(t(lang, "bad_tg"))
        return
    if await q.get_employee_by_tg(session, tg):
        await message.answer(t(lang, "ba_is_employee"))
        return
    await state.update_data(tg=tg)
    await state.set_state(BtpAdminForm.name)
    await message.answer(t(lang, "ask_ba_name"), reply_markup=kb.cancel_kb(lang))


@router.message(BtpAdminForm.name, F.text)
async def btp_admin_name(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    name = " ".join(message.text.split())
    if not 3 <= len(name) <= 120:
        await message.answer(t(lang, "bad_value"))
        return
    btps = await q.list_btps(session, only_active=True)
    if not btps:
        await state.clear()
        await message.answer(t(lang, "create_btp_first"))
        return
    await state.update_data(name=name)
    await state.set_state(BtpAdminForm.btp)
    await message.answer(t(lang, "choose_btp_ba"), reply_markup=kb.btp_choice_kb(btps, "bab", back="fsm_cancel", lang=lang))


@router.callback_query(BtpAdminForm.btp, F.data.startswith("bab:"))
async def btp_admin_create(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, bot: Bot):
    data = await state.get_data()
    btp = await q.get_btp(session, int(cb.data.split(":")[1]))
    if btp is None or "tg" not in data:
        await cb.answer()
        return
    existing = await q.get_btp_admin_rows(session, data["tg"])
    if any(r.btp_id == btp.id for r in existing):
        await cb.answer(t(lang, "ba_exists"), show_alert=True)
        return
    row = BtpAdmin(telegram_id=data["tg"], full_name=data["name"], btp=btp,
                   language=existing[0].language if existing else None)
    session.add(row)
    await session.flush()
    await q.add_audit(session, cb.from_user.id, "btp_admin_add", "btp_admin", row.id, btp.id,
                      name=row.full_name, tg=row.telegram_id)
    await state.clear()
    await safe_edit(cb.message, t(lang, "ba_created", name=esc(row.full_name), btp=esc(btp.name)))
    await safe_send(bot, row.telegram_id, t(row.language or "uz", "ba_notice", btp=esc(btp.name)))
    await cb.answer()


# ------------------------------------------------------------------ Google Sheets
@router.message(F.text.in_(variants("a_btn_sheets")))
async def sheets_menu(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    await state.clear()
    btps = await q.list_btps(session)
    lines = [t(lang, "sheets_head", mode=t(lang, f"mode_{config.sheets_mode}")), ""]
    for b in btps:
        pend, failed = await pending_count(session, b.id)
        lines.append(t(lang, "sheets_line", name=esc(b.name), id=esc(b.spreadsheet_id) if b.spreadsheet_id else "—",
                       pend=pend, failed=failed))
    if not btps:
        lines.append(t(lang, "btp_none"))
    await message.answer("\n".join(lines), reply_markup=kb.btp_choice_kb(btps, "gs", back="close", lang=lang) if btps else None)


@router.callback_query(F.data.startswith("gs:"))
async def sheets_resync(cb: CallbackQuery, session: AsyncSession, lang: str):
    btp_id = int(cb.data.split(":")[1])
    await enqueue_full_resync(session, btp_id)
    await q.add_audit(session, cb.from_user.id, "sheets_resync", "btp", btp_id, btp_id)
    await cb.answer(t(lang, "resync_queued"), show_alert=True)


# ------------------------------------------------------------------ umumiy sozlamalar
@router.message(F.text.in_(variants("a_btn_settings")))
async def settings_menu(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    await state.clear()
    st = await load_settings(session)
    await message.answer(
        t(lang, "settings_card", start=fmt_time(st.work_start), end=fmt_time(st.work_end), grace=st.late_grace,
          norm=st.break_norm, interval=st.break_interval_min, anchor=fmt_date(st.schedule_anchor)),
        reply_markup=kb.settings_kb(lang, EDITABLE))


@router.callback_query(F.data.startswith("st:"))
async def setting_start(cb: CallbackQuery, state: FSMContext, lang: str):
    key = cb.data.split(":")[1]
    if key not in EDITABLE:
        await cb.answer()
        return
    await state.set_state(SettingEdit.value)
    await state.update_data(key=key)
    await cb.message.answer(t(lang, "ask_setting", name=t(lang, f"set_{key}")), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(SettingEdit.value, F.text)
async def setting_save(message: Message, state: FSMContext, session: AsyncSession, lang: str):
    key = (await state.get_data())["key"]
    try:
        value = validate_setting(key, message.text)
    except ValueError:
        await message.answer(t(lang, "bad_value"))
        return
    await q.set_setting(session, key, value)
    await q.add_audit(session, message.from_user.id, "setting", "settings", None, None, key=key, value=value)
    await state.clear()
    await message.answer(t(lang, "setting_saved"))
