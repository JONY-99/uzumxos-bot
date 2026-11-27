from __future__ import annotations

from typing import Sequence

from aiogram.types import (InlineKeyboardButton as B, InlineKeyboardMarkup, KeyboardButton,
                           ReplyKeyboardMarkup)

from database.models import Btp, BtpAdmin, Employee
from utils.i18n import t


def main_menu(lang: str, role: str = "super") -> ReplyKeyboardMarkup:
    k = lambda key: KeyboardButton(text=t(lang, key))  # noqa: E731
    if role == "super":
        rows = [[k("a_btn_pending"), k("a_btn_employees")],
                [k("a_btn_btp"), k("a_btn_btp_admins")],
                [k("a_btn_breaks"), k("a_btn_leaves")],
                [k("a_btn_reports"), k("a_btn_correct")],
                [k("a_btn_settings"), k("a_btn_sheets")]]
    else:  # BTP admin: superadminga tegishli bo'lmagan funksiyalar
        rows = [[k("a_btn_employees"), k("a_btn_breaks")],
                [k("a_btn_leaves"), k("a_btn_reports")],
                [k("a_btn_correct"), k("btn_settings")]]
    return ReplyKeyboardMarkup(resize_keyboard=True, keyboard=rows)


def _kb(rows: list[list[B]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cancel_kb(lang: str) -> InlineKeyboardMarkup:
    """Matn kiritish bosqichidan chiqish."""
    return _kb([[B(text=t(lang, "btn_back"), callback_data="fsm_cancel")]])


def approval_kb(lang: str, emp_id: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=t(lang, "btn_approve"), callback_data=f"ap:{emp_id}"),
                 B(text=t(lang, "btn_reject"), callback_data=f"rj:{emp_id}")]])


def btp_choice_kb(btps: Sequence[Btp], prefix: str, back: str | None = None, lang: str = "uz") -> InlineKeyboardMarkup:
    rows = [[B(text=f"🏢 {b.name}", callback_data=f"{prefix}:{b.id}")] for b in btps]
    if back:
        rows.append([B(text=t(lang, "btn_back"), callback_data=back)])
    return _kb(rows)


def btp_list_kb(btps: Sequence[Btp], lang: str) -> InlineKeyboardMarkup:
    rows = [[B(text=f"{'🏢' if b.is_active else '⛔'} {b.name}", callback_data=f"b:{b.id}")] for b in btps]
    rows.append([B(text=t(lang, "btn_new_btp"), callback_data="bn")])
    return _kb(rows)


def btp_detail_kb(lang: str, btp: Btp) -> InlineKeyboardMarkup:
    return _kb([
        [B(text=t(lang, "btn_set_sheet"), callback_data=f"bs:{btp.id}")],
        [B(text=t(lang, "btn_deactivate") if btp.is_active else t(lang, "btn_activate"),
           callback_data=f"bt:{btp.id}")],
        [B(text=t(lang, "btn_resync"), callback_data=f"gs:{btp.id}")],
        [B(text=t(lang, "btn_back"), callback_data="btps_back")],
    ])


def employees_kb(emps: Sequence[Employee], prefix: str = "e") -> InlineKeyboardMarkup:
    rows = []
    for e in emps[:60]:
        icon = {"approved": "👤", "blocked": "⛔", "pending": "⏳", "rejected": "❌"}.get(e.status, "👤")
        rows.append([B(text=f"{icon} {e.full_name}" + (f" · {e.btp.name}" if e.btp else ""),
                       callback_data=f"{prefix}:{e.id}")])
    return _kb(rows)


def employee_detail_kb(lang: str, emp: Employee, is_super: bool) -> InlineKeyboardMarkup:
    i = emp.id
    rows = [
        [B(text=t(lang, "btn_e_hours"), callback_data=f"eh:{i}"),
         B(text=t(lang, "btn_e_grace"), callback_data=f"eg:{i}")],
        [B(text=t(lang, "btn_e_sched"), callback_data=f"es:{i}"),
         B(text=t(lang, "btn_e_report"), callback_data=f"er:{i}")],
        [B(text=t(lang, "btn_e_correct"), callback_data=f"c:{i}")],
    ]
    if is_super:  # BTP biriktirish va bloklash — faqat superadmin
        rows.insert(0, [B(text=t(lang, "btn_e_btp"), callback_data=f"eb:{i}"),
                        B(text=t(lang, "btn_unblock") if emp.status == "blocked" else t(lang, "btn_block"),
                          callback_data=f"ex:{i}")])
    rows.append([B(text=t(lang, "btn_back"), callback_data="close")])
    return _kb(rows)


def first_state_kb(lang: str, emp_id: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=t(lang, "state_work"), callback_data=f"esf:{emp_id}:work"),
                 B(text=t(lang, "state_off"), callback_data=f"esf:{emp_id}:off")],
                [B(text=t(lang, "btn_back"), callback_data="fsm_cancel")]])


def settings_kb(lang: str, keys: Sequence[str]) -> InlineKeyboardMarkup:
    rows = [[B(text=t(lang, f"set_{k}"), callback_data=f"st:{k}")] for k in keys]
    rows.append([B(text=t(lang, "btn_change_lang"), callback_data="lang_open")])
    return _kb(rows)


def break_decision_kb(lang: str, break_id: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=t(lang, "btn_allow"), callback_data=f"brk_ok:{break_id}"),
                 B(text=t(lang, "btn_deny"), callback_data=f"brk_no:{break_id}")]])


def leave_decision_kb(lang: str, leave_id: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=t(lang, "btn_allow"), callback_data=f"lv_ok:{leave_id}"),
                 B(text=t(lang, "btn_deny"), callback_data=f"lv_no:{leave_id}")]])


def leave_cover_kb(lang: str, leave_id: int, candidates: Sequence[Employee]) -> InlineKeyboardMarkup:
    rows = [[B(text=f"👤 {e.full_name}", callback_data=f"lvc:{leave_id}:{e.id}")] for e in candidates]
    rows.append([B(text=t(lang, "btn_nobody"), callback_data=f"lvc:{leave_id}:0")])
    rows.append([B(text=t(lang, "btn_back"), callback_data=f"lvback:{leave_id}")])
    return _kb(rows)


def correct_shift_kb(lang: str, shift_id: int) -> InlineKeyboardMarkup:
    return _kb([
        [B(text=t(lang, "btn_c_in"), callback_data=f"cin:{shift_id}"),
         B(text=t(lang, "btn_c_out"), callback_data=f"cout:{shift_id}")],
        [B(text=t(lang, "btn_c_photos"), callback_data=f"cph:{shift_id}"),
         B(text=t(lang, "btn_c_del"), callback_data=f"cdel:{shift_id}")],
        [B(text=t(lang, "btn_back"), callback_data="close")],
    ])


def confirm_kb(lang: str, yes: str, no: str = "noop") -> InlineKeyboardMarkup:
    return _kb([[B(text=t(lang, "btn_yes"), callback_data=yes), B(text=t(lang, "btn_back"), callback_data=no)]])


def period_kb(lang: str) -> InlineKeyboardMarkup:
    return _kb([
        [B(text=t(lang, "p_d0"), callback_data="rp:d0"), B(text=t(lang, "p_d1"), callback_data="rp:d1")],
        [B(text=t(lang, "p_w0"), callback_data="rp:w0"), B(text=t(lang, "p_w1"), callback_data="rp:w1")],
        [B(text=t(lang, "p_m0"), callback_data="rp:m0"), B(text=t(lang, "p_m1"), callback_data="rp:m1")],
    ])


def scope_kb(lang: str, period: str, btps: Sequence[Btp], include_all: bool = True) -> InlineKeyboardMarkup:
    rows = []
    if include_all:
        rows.append([B(text=t(lang, "rep_all_btp"), callback_data=f"rps:{period}:all")])
    rows += [[B(text=f"🏢 {b.name}", callback_data=f"rps:{period}:b{b.id}")] for b in btps]
    rows.append([B(text=t(lang, "btn_back"), callback_data="rp_back")])
    return _kb(rows)


def btp_admins_kb(rows_: Sequence[BtpAdmin], lang: str) -> InlineKeyboardMarkup:
    rows = [[B(text=f"👔 {a.full_name} · {a.btp.name}", callback_data=f"ba:{a.id}")] for a in rows_]
    rows.append([B(text=t(lang, "btn_add_btp_admin"), callback_data="ban")])
    return _kb(rows)


def btp_admin_detail_kb(lang: str, row_id: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=t(lang, "btn_remove"), callback_data=f"bad:{row_id}")],
                [B(text=t(lang, "btn_back"), callback_data="close")]])
