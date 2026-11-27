"""Boshqa hech bir handler ushlamagan xabarlar."""
from __future__ import annotations

from aiogram import Router
from aiogram.types import Message

from database.models import Employee
from utils.i18n import t

router = Router(name="fallback")


@router.message()
async def fallback(message: Message, employee: Employee | None, staff: bool, lang: str):
    if staff:
        await message.answer(t(lang, "use_menu"))
    elif employee is None:
        await message.answer(t("uz", "not_registered"))
    elif employee.status == "approved" and employee.pending_action:
        await message.answer(t(lang, "need_photo" if employee.pending_action in ("checkin", "checkout", "break_return")
                               else "need_text"))
    else:
        await message.answer(t(lang, "use_menu"))
