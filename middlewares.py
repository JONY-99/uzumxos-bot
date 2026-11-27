from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from database import queries as q
from utils.security import is_admin


class DbSessionMiddleware(BaseMiddleware):
    """Har bir update uchun bitta sessiya; muvaffaqiyatli tugasa commit qilinadi."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]):
        self.factory = factory

    async def __call__(self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
                       event: TelegramObject, data: dict[str, Any]) -> Any:
        async with self.factory() as session:
            data["session"] = session
            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise


class UserMiddleware(BaseMiddleware):
    """Rolni aniqlaydi va data ga qo'shadi:
    admin (superadmin), btp_admin (BTP egasi), staff (ikkalasidan biri),
    scope (None = barcha BTP, ro'yxat = faqat shu BTPlar), employee, lang, lang_chosen."""

    async def __call__(self, handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        user = getattr(event, "from_user", None)
        session: AsyncSession = data["session"]
        admin = bool(user and is_admin(user.id))
        btp_rows = [] if (admin or not user) else list(await q.get_btp_admin_rows(session, user.id))
        employee = None
        if user and not admin and not btp_rows:
            employee = await q.get_employee_by_tg(session, user.id)

        if admin:
            lang_chosen = await q.admin_lang_is_set(session)
            lang = await q.get_admin_lang(session)
        elif btp_rows:
            lang = btp_rows[0].language or "uz"
            lang_chosen = bool(btp_rows[0].language)
        elif employee:
            lang, lang_chosen = employee.language, True
        else:
            lang, lang_chosen = "uz", False

        data.update(admin=admin, btp_admin=bool(btp_rows), staff=admin or bool(btp_rows),
                    scope=None if admin else [r.btp_id for r in btp_rows],
                    employee=employee, lang=lang, lang_chosen=lang_chosen)
        return await handler(event, data)


class MenuResetMiddleware(BaseMiddleware):
    """Menyu tugmasi bosilsa, tugallanmagan forma (FSM) bekor qilinadi.
    Aks holda tugma matni forma qiymati sifatida qabul qilinib qolardi."""

    def __init__(self, menu_texts: set[str]):
        self.menu_texts = menu_texts

    async def __call__(self, handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        if isinstance(event, Message) and event.text in self.menu_texts:
            state = data.get("state")
            if state is not None:
                await state.clear()
                data["raw_state"] = None
        return await handler(event, data)
