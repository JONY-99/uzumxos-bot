from __future__ import annotations

import html
import re

from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject

from config import config


def is_admin(user_id: int | None) -> bool:
    return bool(user_id) and user_id == config.admin_id


class IsAdmin(BaseFilter):
    """Admin Telegram ID orqali aniqlanadi."""

    async def __call__(self, event: TelegramObject) -> bool:
        user = getattr(event, "from_user", None)
        return bool(user and is_admin(user.id))


def normalize_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 9:  # 901234567 -> 998901234567
        digits = "998" + digits
    if not 11 <= len(digits) <= 15:
        return None
    return "+" + digits


def esc(value: object) -> str:
    """Telegram HTML uchun xavfsiz matn."""
    return html.escape(str(value if value is not None else ""))


class IsStaff(BaseFilter):
    """Superadmin yoki BTP admin (rol middleware tomonidan `staff` bayrog'i orqali aniqlanadi)."""

    async def __call__(self, event: TelegramObject, staff: bool = False) -> bool:
        return staff
