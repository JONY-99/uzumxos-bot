from __future__ import annotations

from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
                           ReplyKeyboardMarkup)

from utils.i18n import t


def main_menu(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(resize_keyboard=True, keyboard=[
        [KeyboardButton(text=t(lang, "btn_checkin")), KeyboardButton(text=t(lang, "btn_checkout"))],
        [KeyboardButton(text=t(lang, "btn_break"))],
        [KeyboardButton(text=t(lang, "btn_report")), KeyboardButton(text=t(lang, "btn_schedule"))],
        [KeyboardButton(text=t(lang, "btn_leave")), KeyboardButton(text=t(lang, "btn_settings"))],
    ])


def phone_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, keyboard=[
        [KeyboardButton(text=t(lang, "btn_send_phone"), request_contact=True)]])


def lang_kb(prefix: str, back_lang: str | None = None) -> InlineKeyboardMarkup:
    """Til tanlash. `back_lang` berilsa, «Orqaga» tugmasi qo'shiladi."""
    rows = [[InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data=f"{prefix}:uz"),
             InlineKeyboardButton(text="🇷🇺 Русский", callback_data=f"{prefix}:ru")]]
    if back_lang:
        rows.append([InlineKeyboardButton(text=t(back_lang, "btn_back"), callback_data="close")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cancel_photo_kb(lang: str) -> InlineKeyboardMarkup:
    """Surat/matn kutilayotgan bosqichdan orqaga qaytish."""
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="pa_cancel")]])


def cash_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "btn_cash_yes"), callback_data="cash:yes"),
         InlineKeyboardButton(text=t(lang, "btn_cash_no"), callback_data="cash:no")],
        [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="pa_cancel")]])


def break_go_kb(lang: str, break_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t(lang, "btn_break_go"), callback_data=f"brk_go:{break_id}")]])


def break_back_kb(lang: str, break_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t(lang, "btn_break_back"), callback_data=f"brk_back:{break_id}")]])


def settings_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "btn_change_lang"), callback_data="lang_open")],
        [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="close")]])
