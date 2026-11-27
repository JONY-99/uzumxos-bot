"""Admin hisobotlari: kunlik / haftalik / oylik, BTP va xodim kesimida (matn + Excel)."""
from __future__ import annotations

from datetime import date, timedelta

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from keyboards import admin as kb
from services.excel_service import build_excel
from services.report_service import build_report, format_employee_text, format_text
from services.settings_service import load_settings
from utils.i18n import t, variants
from utils.notify import safe_edit, split_text
from handlers.helpers import can_access
from utils.security import IsStaff
from utils.time_utils import month_bounds, now_local, week_bounds

router = Router(name="reports")
router.message.filter(IsStaff())
router.callback_query.filter(IsStaff())


def resolve_period(code: str, today: date) -> tuple[date, date]:
    if code == "d0":
        return today, today
    if code == "d1":
        y = today - timedelta(days=1)
        return y, y
    if code == "w0":
        return week_bounds(today)[0], today
    if code == "w1":
        s, _ = week_bounds(today - timedelta(days=7))
        return s, s + timedelta(days=6)
    if code == "m0":
        return month_bounds(today.year, today.month)[0], today
    prev = today.replace(day=1) - timedelta(days=1)  # m1
    return month_bounds(prev.year, prev.month)


async def _send(message: Message, session: AsyncSession, lang: str, period: str,
                btp_id: int | None = None, emp_id: int | None = None) -> None:
    st = await load_settings(session)
    now = now_local()
    start, end = resolve_period(period, now.date())
    report = await build_report(session, start, end, st, now, btp_id=btp_id, emp_id=emp_id)
    text = format_employee_text(report, lang) if emp_id else format_text(report, lang)
    for part in split_text(text):
        await message.answer(part)
    name = f"davomat_{start:%Y%m%d}_{end:%Y%m%d}.xlsx"
    await message.answer_document(BufferedInputFile(build_excel(report, lang), filename=name),
                                  caption=t(lang, "excel_caption"))


@router.message(F.text.in_(variants("a_btn_reports")))
async def reports_menu(message: Message, state: FSMContext, lang: str):
    await state.clear()
    await message.answer(t(lang, "choose_period"), reply_markup=kb.period_kb(lang))


@router.callback_query(F.data.startswith("rp:"))
async def choose_scope(cb: CallbackQuery, session: AsyncSession, lang: str, scope):
    period = cb.data.split(":")[1]
    btps = [b for b in await q.list_btps(session) if can_access(scope, b.id)]
    if scope is not None and len(btps) == 1:  # BTP admin bitta BTP egasi — tanlash shart emas
        await cb.answer(t(lang, "preparing"))
        await _send(cb.message, session, lang, period, btp_id=btps[0].id)
        return
    await safe_edit(cb.message, t(lang, "choose_scope"), kb.scope_kb(lang, period, btps, include_all=scope is None))
    await cb.answer()


@router.callback_query(F.data == "rp_back")
async def back_to_periods(cb: CallbackQuery, lang: str):
    await safe_edit(cb.message, t(lang, "choose_period"), kb.period_kb(lang))
    await cb.answer()


@router.callback_query(F.data.startswith("rps:"))
async def make_report(cb: CallbackQuery, session: AsyncSession, lang: str, scope):
    _, period, target = cb.data.split(":")
    btp_id = int(target[1:]) if target.startswith("b") else None
    if (btp_id is None and scope is not None) or (btp_id is not None and not can_access(scope, btp_id)):
        await cb.answer()
        return
    await cb.answer(t(lang, "preparing"))
    await _send(cb.message, session, lang, period, btp_id=btp_id)


@router.callback_query(F.data.startswith("er:"))
async def employee_report(cb: CallbackQuery, session: AsyncSession, lang: str, scope):
    emp = await q.get_employee(session, int(cb.data.split(":")[1]))
    if emp is None or not can_access(scope, emp.btp_id):
        await cb.answer()
        return
    await cb.answer(t(lang, "preparing"))
    await _send(cb.message, session, lang, "m0", emp_id=emp.id)
