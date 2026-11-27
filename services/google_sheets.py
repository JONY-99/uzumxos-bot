"""Google Sheets backend: `live` (gspread) yoki `mock` (CSV fayllar, test rejimi)."""
from __future__ import annotations

import asyncio
import csv
import logging
import re
from pathlib import Path
from typing import Protocol

from config import config

log = logging.getLogger(__name__)
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class NotConfigured(Exception):
    """BTP uchun Spreadsheet ID kiritilmagan (urinishlar sanalmaydi, keyinroq qayta uriniladi)."""


class SheetsBackend(Protocol):
    async def upsert_row(self, book: str, sheet: str, header: list[str], row: list) -> None: ...
    async def upsert_rows(self, book: str, sheet: str, header: list[str], rows: list[list]) -> None: ...
    async def replace_sheet(self, book: str, sheet: str, header: list[str], rows: list[list]) -> None: ...


# ------------------------------------------------------------------ mock
class MockBackend:
    """Test rejimi: har bir varaq mock_sheets/<book>/<varaq>.csv fayli. Birinchi ustun — kalit."""

    def __init__(self, root: Path):
        self.root = root

    def _path(self, book: str, sheet: str) -> Path:
        safe = lambda s: re.sub(r"[^\w\-]+", "_", s)  # noqa: E731
        p = self.root / safe(book)
        p.mkdir(parents=True, exist_ok=True)
        return p / f"{safe(sheet)}.csv"

    @staticmethod
    def _read(p: Path) -> list[list[str]]:
        if not p.exists():
            return []
        with p.open(newline="", encoding="utf-8") as f:
            return list(csv.reader(f))

    @staticmethod
    def _write(p: Path, rows: list[list]) -> None:
        with p.open("w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(rows)

    async def upsert_row(self, book, sheet, header, row):
        p = self._path(book, sheet)
        data = self._read(p) or [header]
        data[0] = [str(x) for x in header]
        new = [str(x) for x in row]
        for i in range(1, len(data)):
            if data[i] and data[i][0] == new[0]:
                data[i] = new
                break
        else:
            data.append(new)
        self._write(p, data)

    async def upsert_rows(self, book, sheet, header, rows):
        for row in rows:
            await self.upsert_row(book, sheet, header, row)

    async def replace_sheet(self, book, sheet, header, rows):
        self._write(self._path(book, sheet), [header] + [[str(x) for x in r] for r in rows])


# ------------------------------------------------------------------ live
class LiveBackend:
    def __init__(self, credentials_path: Path):
        self.credentials_path = credentials_path
        self._gc = None
        self._ws_cache: dict[tuple[str, str], object] = {}

    def _client(self):
        if self._gc is None:
            import gspread
            from google.oauth2.service_account import Credentials
            creds = Credentials.from_service_account_file(str(self.credentials_path), scopes=SCOPES)
            self._gc = gspread.authorize(creds)
        return self._gc

    def _worksheet(self, book: str, sheet: str, header: list[str]):
        import gspread
        key = (book, sheet)
        ws = self._ws_cache.get(key)
        if ws is None:
            sh = self._client().open_by_key(book)
            try:
                ws = sh.worksheet(sheet)
            except gspread.WorksheetNotFound:
                ws = sh.add_worksheet(title=sheet, rows=1000, cols=max(len(header), 10))
            if not ws.row_values(1):
                ws.update(range_name="A1", values=[header])
                ws.freeze(rows=1)
            self._ws_cache[key] = ws
        return ws

    def _upsert(self, book, sheet, header, row):
        ws = self._worksheet(book, sheet, header)
        cell = ws.find(str(row[0]), in_column=1)
        values = [[str(x) for x in row]]
        if cell:
            ws.update(range_name=f"A{cell.row}", values=values)
        else:
            ws.append_row(values[0], value_input_option="USER_ENTERED")

    def _upsert_many(self, book, sheet, header, rows):
        """Bir nechta qatorni kam API chaqiruvi bilan yangilaydi (Google limiti uchun)."""
        ws = self._worksheet(book, sheet, header)
        index = {k: i for i, k in enumerate(ws.col_values(1), start=1)}
        updates, new = [], []
        for row in rows:
            values = [str(x) for x in row]
            if values[0] in index:
                updates.append({"range": f"A{index[values[0]]}", "values": [values]})
            else:
                new.append(values)
        if updates:
            ws.batch_update(updates, value_input_option="USER_ENTERED")
        if new:
            ws.append_rows(new, value_input_option="USER_ENTERED")

    def _replace(self, book, sheet, header, rows):
        ws = self._worksheet(book, sheet, header)
        ws.clear()
        ws.update(range_name="A1", values=[header] + [[str(x) for x in r] for r in rows])
        ws.freeze(rows=1)

    async def upsert_row(self, book, sheet, header, row):
        await asyncio.to_thread(self._upsert, book, sheet, header, row)

    async def upsert_rows(self, book, sheet, header, rows):
        await asyncio.to_thread(self._upsert_many, book, sheet, header, rows)

    async def replace_sheet(self, book, sheet, header, rows):
        await asyncio.to_thread(self._replace, book, sheet, header, rows)


_backend: SheetsBackend | None = None


def get_backend() -> SheetsBackend:
    global _backend
    if _backend is None:
        if config.sheets_mode == "live":
            _backend = LiveBackend(config.google_credentials_path)
        else:
            _backend = MockBackend(config.mock_sheets_dir)
    return _backend
