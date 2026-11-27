"""Loyiha sozlamalari (.env dan o'qiladi)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int = 0) -> int:
    raw = os.getenv(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


def _path(name: str, default: str) -> Path:
    p = Path(os.getenv(name, default))
    return p if p.is_absolute() else BASE_DIR / p


def _db_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        user = os.getenv("POSTGRES_USER", "uzum")
        pwd = os.getenv("POSTGRES_PASSWORD", "change_me")
        db = os.getenv("POSTGRES_DB", "uzum_btp")
        url = f"postgresql+asyncpg://{user}:{pwd}@localhost:5432/{db}"
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_id: int
    database_url: str
    timezone: str
    sheets_mode: str  # live | mock | off
    google_credentials_path: Path
    mock_sheets_dir: Path
    backup_dir: Path
    backup_keep_days: int

    def validate(self) -> None:
        errors = []
        if not self.bot_token or ":" not in self.bot_token:
            errors.append("BOT_TOKEN .env faylida kiritilmagan yoki noto'g'ri")
        if not self.admin_id:
            errors.append("ADMIN_ID .env faylida kiritilmagan")
        if self.sheets_mode not in ("live", "mock", "off"):
            errors.append("SHEETS_MODE: live | mock | off bo'lishi kerak")
        if self.sheets_mode == "live" and not self.google_credentials_path.exists():
            errors.append(f"Google kaliti topilmadi: {self.google_credentials_path}")
        if errors:
            raise SystemExit("Sozlama xatolari:\n - " + "\n - ".join(errors))


config = Config(
    bot_token=os.getenv("BOT_TOKEN", "").strip(),
    admin_id=_int("ADMIN_ID"),
    database_url=_db_url(),
    timezone=os.getenv("TIMEZONE", "Asia/Tashkent").strip() or "Asia/Tashkent",
    sheets_mode=os.getenv("SHEETS_MODE", "mock").strip().lower(),
    google_credentials_path=_path("GOOGLE_CREDENTIALS_PATH", "google_credentials/credentials.json"),
    mock_sheets_dir=_path("MOCK_SHEETS_DIR", "mock_sheets"),
    backup_dir=_path("BACKUP_DIR", "backups"),
    backup_keep_days=_int("BACKUP_KEEP_DAYS", 14),
)
