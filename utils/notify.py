"""Xabar yuborish yordamchilari (bloklangan foydalanuvchi botni to'xtatmasligi uchun)."""
from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from database import queries as q
from utils.i18n import t

log = logging.getLogger(__name__)


async def safe_send(bot: Bot, chat_id: int, text: str,
                    reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup | None = None) -> bool:
    try:
        await bot.send_message(chat_id, text, reply_markup=reply_markup)
        return True
    except TelegramAPIError as exc:
        log.warning("Xabar yuborilmadi (chat=%s): %s", chat_id, exc)
        return False


async def notify_admin(bot: Bot, session: AsyncSession, key: str,
                       markup: InlineKeyboardMarkup | None = None, **kw) -> bool:
    lang = await q.get_admin_lang(session)
    return await safe_send(bot, config.admin_id, t(lang, key, **kw), markup)


async def notify_employee(bot: Bot, emp, key: str, markup=None, **kw) -> bool:
    return await safe_send(bot, emp.telegram_id, t(emp.language, key, **kw), markup)


def split_text(text: str, limit: int = 3900) -> list[str]:
    parts, cur = [], ""
    for line in text.split("\n"):
        if len(cur) + len(line) + 1 > limit and cur:
            parts.append(cur)
            cur = ""
        cur += line + "\n"
    if cur.strip():
        parts.append(cur)
    return parts


async def safe_edit(message, text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    """Xabarni tahrirlaydi; o'zgarish bo'lmasa yoki xabar eskirgan bo'lsa jim o'tadi."""
    try:
        await message.edit_text(text, reply_markup=markup)
    except TelegramAPIError:
        pass


async def notify_btp_admins(bot: Bot, session: AsyncSession, btp_id: int | None, key: str,
                            photo: str | None = None, markup_fn=None, **kw) -> int:
    """BTP adminlariga (har biriga o'z tilida) xabar yuboradi. BTPda admin bo'lmasa — superadminga.
    `markup_fn(lang)` til bo'yicha tugmalar yaratadi. Qaytaradi: yetkazilganlar soni."""
    targets: dict[int, str] = {}
    if btp_id:
        for row in await q.get_btp_admins_for_btp(session, btp_id):
            targets[row.telegram_id] = row.language or "uz"
    if not targets:
        targets[config.admin_id] = await q.get_admin_lang(session)
    sent = 0
    for chat_id, lang in targets.items():
        text = t(lang, key, **kw)
        markup = markup_fn(lang) if markup_fn else None
        try:
            if photo:
                await bot.send_photo(chat_id, photo, caption=text[:1024], reply_markup=markup)
            else:
                await bot.send_message(chat_id, text, reply_markup=markup)
            sent += 1
        except TelegramAPIError as exc:
            log.warning("BTP adminga yuborilmadi (chat=%s): %s", chat_id, exc)
            if photo and await safe_send(bot, chat_id, text, markup):
                sent += 1
    return sent
