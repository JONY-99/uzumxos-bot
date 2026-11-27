"""Superadmin va BTP admin uchun umumiy funksiyalar: xodimlar, davomatni tuzatish, tanaffuslar, javob so'rovlari.
BTP admin faqat o'z BTPlari doirasida ishlaydi (`scope`)."""
from __future__ import annotations

from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from database import queries as q
from database.models import Break, Employee, LeaveRequest, Shift
from handlers.helpers import can_access, emp_card, parse_hours, shift_card, touch_employee
from keyboards import admin as kb
from services import attendance_service
from services.schedule_service import works_on
from services.settings_service import load_settings
from utils.i18n import t, variants
from utils.notify import notify_employee, safe_edit
from utils.security import IsStaff, esc
from utils.time_utils import fmt_date, fmt_dt, fmt_time, now_local, parse_date, parse_hhmm, today_local

router = Router(name="staff")
router.message.filter(IsStaff())
router.callback_query.filter(IsStaff())


class EmpHours(StatesGroup):
    value = State()


class EmpGrace(StatesGroup):
    value = State()


class EmpSchedule(StatesGroup):
    date = State()


class Correct(StatesGroup):
    date = State()
    new_shift = State()
    time = State()


async def _emp(session: AsyncSession, emp_id: int, scope) -> Employee | None:
    """Xodimni qaytaradi, faqat admin shu BTPga ruxsatli bo'lsa."""
    emp = await q.get_employee(session, emp_id)
    return emp if emp is not None and can_access(scope, emp.btp_id) else None


# ------------------------------------------------------------------ xodimlar
@router.message(F.text.in_(variants("a_btn_employees")))
async def employees_menu(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    await state.clear()
    emps = await q.list_employees(session, ("approved", "blocked"), btp_ids=scope)
    if not emps:
        await message.answer(t(lang, "no_employees"))
        return
    await message.answer(t(lang, "employees_list", n=len(emps)), reply_markup=kb.employees_kb(emps, "e"))


@router.callback_query(F.data.startswith("e:"))
async def employee_detail(cb: CallbackQuery, session: AsyncSession, lang: str, scope, admin: bool):
    emp = await _emp(session, int(cb.data.split(":")[1]), scope)
    if emp is None:
        await cb.answer()
        return
    st = await load_settings(session)
    await cb.message.answer(emp_card(emp, lang, st), reply_markup=kb.employee_detail_kb(lang, emp, admin))
    await cb.answer()


@router.callback_query(F.data.startswith("eh:"))
async def emp_hours_start(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, scope):
    emp = await _emp(session, int(cb.data.split(":")[1]), scope)
    if emp is None:
        await cb.answer()
        return
    await state.set_state(EmpHours.value)
    await state.update_data(emp_id=emp.id)
    await cb.message.answer(t(lang, "ask_hours"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(EmpHours.value, F.text)
async def emp_hours_save(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    emp = await _emp(session, (await state.get_data())["emp_id"], scope)
    try:
        start, end = parse_hours(message.text)
    except ValueError:
        await message.answer(t(lang, "bad_value"))
        return
    if emp is None:
        await state.clear()
        return
    emp.work_start, emp.work_end = start, end
    await touch_employee(session, emp, message.from_user.id, "set_hours", start=fmt_time(start), end=fmt_time(end))
    await state.clear()
    await message.answer(t(lang, "saved"))


@router.callback_query(F.data.startswith("eg:"))
async def emp_grace_start(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, scope):
    emp = await _emp(session, int(cb.data.split(":")[1]), scope)
    if emp is None:
        await cb.answer()
        return
    await state.set_state(EmpGrace.value)
    await state.update_data(emp_id=emp.id)
    await cb.message.answer(t(lang, "ask_grace"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(EmpGrace.value, F.text)
async def emp_grace_save(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    emp = await _emp(session, (await state.get_data())["emp_id"], scope)
    raw = message.text.strip()
    try:
        grace = None if raw in ("-", "—") else int(raw)
        if grace is not None and not 0 <= grace <= 240:
            raise ValueError
    except ValueError:
        await message.answer(t(lang, "bad_value"))
        return
    if emp is None:
        await state.clear()
        return
    emp.late_grace = grace
    await touch_employee(session, emp, message.from_user.id, "set_grace", grace=grace)
    await state.clear()
    await message.answer(t(lang, "saved"))


@router.callback_query(F.data.startswith("es:"))
async def emp_sched_start(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, scope):
    emp = await _emp(session, int(cb.data.split(":")[1]), scope)
    if emp is None:
        await cb.answer()
        return
    await state.set_state(EmpSchedule.date)
    await state.update_data(emp_id=emp.id)
    await cb.message.answer(t(lang, "ask_sched_date"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(EmpSchedule.date, F.text)
async def emp_sched_date(message: Message, state: FSMContext, lang: str):
    try:
        d = parse_date(message.text)
    except ValueError:
        await message.answer(t(lang, "bad_date"))
        return
    data = await state.get_data()
    await state.update_data(sched_date=d.isoformat())
    await message.answer(t(lang, "ask_first_state", date=fmt_date(d)), reply_markup=kb.first_state_kb(lang, data["emp_id"]))


@router.callback_query(EmpSchedule.date, F.data.startswith("esf:"))
async def emp_sched_save(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, scope):
    _, emp_id, first = cb.data.split(":")
    data = await state.get_data()
    emp = await _emp(session, int(emp_id), scope)
    if emp is None or "sched_date" not in data or first not in ("work", "off"):
        await cb.answer()
        return
    emp.schedule_start = datetime.fromisoformat(data["sched_date"]).date()
    emp.schedule_first_state = first
    await touch_employee(session, emp, cb.from_user.id, "set_schedule", start=data["sched_date"], first=first)
    await state.clear()
    await safe_edit(cb.message, t(lang, "saved"))
    await cb.answer()


# ------------------------------------------------------------------ tanaffuslar
@router.message(F.text.in_(variants("a_btn_breaks")))
async def breaks_today(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    await state.clear()
    today = today_local()
    breaks = [b for b in await q.get_breaks(session, today, today) if can_access(scope, b.employee.btp_id)]
    if not breaks:
        await message.answer(t(lang, "no_breaks"))
        return
    lines = [t(lang, "breaks_head", date=fmt_date(today)), ""]
    for b in breaks:
        lines.append(t(lang, "break_line", name=esc(b.employee.full_name), status=t(lang, f"bstatus_{b.status}"),
                       req=fmt_time(b.requested_at), start=fmt_time(b.started_at), end=fmt_time(b.ended_at),
                       dur=b.duration_minutes, ded=b.deduction_minutes))
    await message.answer("\n".join(lines))
    for b in breaks:
        if b.status == "pending":
            await message.answer(t(lang, "admin_break_request", name=esc(b.employee.full_name),
                                   btp=esc(b.employee.btp.name if b.employee.btp else "—"),
                                   time=fmt_time(b.requested_at)), reply_markup=kb.break_decision_kb(lang, b.id))


# ------------------------------------------------------------------ javob so'rovlari
def _leave_text(lv: LeaveRequest, lang: str) -> str:
    return t(lang, "admin_leave_request", name=esc(lv.employee.full_name),
             btp=esc(lv.employee.btp.name if lv.employee.btp else "—"), date=fmt_date(lv.day),
             comment=esc(lv.comment))


@router.message(F.text.in_(variants("a_btn_leaves")))
async def leaves_menu(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    await state.clear()
    leaves = await q.list_pending_leaves(session, scope)
    if not leaves:
        await message.answer(t(lang, "no_leaves"))
        return
    for lv in leaves:
        await message.answer(_leave_text(lv, lang), reply_markup=kb.leave_decision_kb(lang, lv.id))


async def _finalize_leave(session: AsyncSession, bot: Bot, lv: LeaveRequest, cover: Employee | None,
                          actor: int) -> str:
    """Javobni tasdiqlaydi: xodim uchun kun dam, sherigi (almashtiruvchi) uchun ish kuni bo'ladi."""
    lv.status, lv.decided_at, lv.decided_by, lv.cover = "approved", now_local(), actor, cover
    await session.flush()
    await q.set_override(session, lv.employee_id, lv.day, "off", "leave", lv.id)
    if cover is not None:
        await q.set_override(session, cover.id, lv.day, "work", "cover", lv.id)
    await q.add_audit(session, actor, "leave_approve", "leave", lv.id, lv.btp_id, employee=lv.employee.full_name,
                      day=lv.day, cover=cover.full_name if cover else "")
    await q.enqueue_sync(session, lv.btp_id, "schedule")
    await q.enqueue_sync(session, lv.btp_id, "monthly", extra=lv.day.strftime("%Y-%m"))
    await notify_employee(bot, lv.employee, "leave_approved_emp", date=fmt_date(lv.day))
    if cover is not None:
        await notify_employee(bot, cover, "leave_cover_notice", name=esc(lv.employee.full_name), date=fmt_date(lv.day))
    return cover.full_name if cover else "—"


@router.callback_query(F.data.startswith("lv_ok:"))
async def leave_approve(cb: CallbackQuery, session: AsyncSession, lang: str, scope, bot: Bot):
    lv = await q.get_leave(session, int(cb.data.split(":")[1]))
    if lv is None or not can_access(scope, lv.btp_id):
        await cb.answer()
        return
    if lv.status != "pending":
        await cb.answer(t(lang, "already_handled"), show_alert=True)
        return
    st = await load_settings(session)
    overrides = await q.get_overrides(session, lv.day, lv.day)
    candidates = []
    for e in await q.list_employees(session, ("approved",), btp_id=lv.btp_id):
        if e.id == lv.employee_id or works_on(e, st, lv.day, overrides):
            continue  # sherigi — o'sha kuni ishlamaydigan xodim
        if await q.has_active_leave(session, e.id, lv.day):
            continue
        candidates.append(e)
    if len(candidates) > 1:
        await safe_edit(cb.message, t(lang, "leave_choose_cover", name=esc(lv.employee.full_name), date=fmt_date(lv.day)),
                        kb.leave_cover_kb(lang, lv.id, candidates))
        await cb.answer()
        return
    cover_name = await _finalize_leave(session, bot, lv, candidates[0] if candidates else None, cb.from_user.id)
    await safe_edit(cb.message, t(lang, "leave_done_admin", name=esc(lv.employee.full_name), date=fmt_date(lv.day),
                                  cover=esc(cover_name)))
    await cb.answer()


@router.callback_query(F.data.startswith("lvc:"))
async def leave_pick_cover(cb: CallbackQuery, session: AsyncSession, lang: str, scope, bot: Bot):
    _, leave_id, emp_id = cb.data.split(":")
    lv = await q.get_leave(session, int(leave_id))
    if lv is None or not can_access(scope, lv.btp_id):
        await cb.answer()
        return
    if lv.status != "pending":
        await cb.answer(t(lang, "already_handled"), show_alert=True)
        return
    cover = None
    if emp_id != "0":
        cover = await q.get_employee(session, int(emp_id))
        if cover is None or cover.btp_id != lv.btp_id or cover.status != "approved":
            await cb.answer()
            return
    cover_name = await _finalize_leave(session, bot, lv, cover, cb.from_user.id)
    await safe_edit(cb.message, t(lang, "leave_done_admin", name=esc(lv.employee.full_name), date=fmt_date(lv.day),
                                  cover=esc(cover_name)))
    await cb.answer()


@router.callback_query(F.data.startswith("lvback:"))
async def leave_back(cb: CallbackQuery, session: AsyncSession, lang: str, scope):
    lv = await q.get_leave(session, int(cb.data.split(":")[1]))
    if lv is None or not can_access(scope, lv.btp_id):
        await cb.answer()
        return
    await safe_edit(cb.message, _leave_text(lv, lang), kb.leave_decision_kb(lang, lv.id))
    await cb.answer()


@router.callback_query(F.data.startswith("lv_no:"))
async def leave_reject(cb: CallbackQuery, session: AsyncSession, lang: str, scope, bot: Bot):
    lv = await q.get_leave(session, int(cb.data.split(":")[1]))
    if lv is None or not can_access(scope, lv.btp_id):
        await cb.answer()
        return
    if lv.status != "pending":
        await cb.answer(t(lang, "already_handled"), show_alert=True)
        return
    lv.status, lv.decided_at, lv.decided_by = "rejected", now_local(), cb.from_user.id
    await q.add_audit(session, cb.from_user.id, "leave_reject", "leave", lv.id, lv.btp_id,
                      employee=lv.employee.full_name, day=lv.day)
    await safe_edit(cb.message, t(lang, "leave_rejected_admin", name=esc(lv.employee.full_name), date=fmt_date(lv.day)))
    await notify_employee(bot, lv.employee, "leave_rejected_emp", date=fmt_date(lv.day))
    await cb.answer()


# ------------------------------------------------------------------ davomatni tuzatish
@router.message(F.text.in_(variants("a_btn_correct")))
async def correct_menu(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    await state.clear()
    emps = await q.list_employees(session, ("approved", "blocked"), btp_ids=scope)
    if not emps:
        await message.answer(t(lang, "no_employees"))
        return
    await message.answer(t(lang, "choose_employee"), reply_markup=kb.employees_kb(emps, "c"))


@router.callback_query(F.data.startswith("c:"))
async def correct_pick_employee(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, scope):
    emp = await _emp(session, int(cb.data.split(":")[1]), scope)
    if emp is None:
        await cb.answer()
        return
    await state.set_state(Correct.date)
    await state.update_data(emp_id=emp.id)
    await cb.message.answer(t(lang, "ask_date"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(Correct.date, F.text)
async def correct_date(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    try:
        d = parse_date(message.text)
    except ValueError:
        await message.answer(t(lang, "bad_date"))
        return
    emp = await _emp(session, (await state.get_data())["emp_id"], scope)
    await state.clear()
    if emp is None:
        return
    shift = await q.get_shift_on(session, emp.id, d)
    if shift:
        await message.answer(shift_card(shift, lang), reply_markup=kb.correct_shift_kb(lang, shift.id))
    else:
        await message.answer(t(lang, "no_shift_on", date=fmt_date(d)),
                             reply_markup=kb.confirm_kb(lang, f"cnew:{emp.id}:{d.strftime('%Y%m%d')}"))


@router.callback_query(F.data.startswith("cnew:"))
async def correct_new(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, scope):
    _, emp_id, ymd = cb.data.split(":")
    if await _emp(session, int(emp_id), scope) is None:
        await cb.answer()
        return
    await state.set_state(Correct.new_shift)
    await state.update_data(emp_id=int(emp_id), ymd=ymd)
    await cb.message.answer(t(lang, "ask_new_shift"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(Correct.new_shift, F.text)
async def correct_new_save(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    data = await state.get_data()
    try:
        cin_t, cout_t = parse_hours(message.text)
        if cin_t is None:
            raise ValueError
        d = datetime.strptime(data["ymd"], "%Y%m%d").date()
    except ValueError:
        await message.answer(t(lang, "bad_value"))
        return
    emp = await _emp(session, data["emp_id"], scope)
    if emp is None or await q.get_shift_on(session, emp.id, d):
        await state.clear()
        return
    st = await load_settings(session)
    shift = Shift(employee=emp, btp=emp.btp, work_date=d, check_in=datetime.combine(d, cin_t),
                  check_out=datetime.combine(d, cout_t), status="closed", corrected=True)
    session.add(shift)
    await session.flush()
    await attendance_service.recalc_shift(session, shift, emp, st)
    await q.add_audit(session, message.from_user.id, "shift_create", "shift", shift.id, shift.btp_id,
                      employee=emp.full_name, date=d, cin=fmt_time(shift.check_in), cout=fmt_time(shift.check_out))
    await attendance_service.enqueue_shift_sync(session, shift)
    await state.clear()
    await message.answer(shift_card(shift, lang), reply_markup=kb.correct_shift_kb(lang, shift.id))


async def _shift(session: AsyncSession, shift_id: int, scope) -> Shift | None:
    shift = await q.get_shift(session, shift_id)
    return shift if shift is not None and can_access(scope, shift.btp_id) else None


@router.callback_query(F.data.startswith(("cin:", "cout:")))
async def correct_time_start(cb: CallbackQuery, state: FSMContext, session: AsyncSession, lang: str, scope):
    field, shift_id = cb.data.split(":")
    if await _shift(session, int(shift_id), scope) is None:
        await cb.answer()
        return
    await state.set_state(Correct.time)
    await state.update_data(shift_id=int(shift_id), field=field)
    await cb.message.answer(t(lang, "ask_time"), reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(Correct.time, F.text)
async def correct_time_save(message: Message, state: FSMContext, session: AsyncSession, lang: str, scope):
    data = await state.get_data()
    shift = await _shift(session, data["shift_id"], scope)
    try:
        new_t = parse_hhmm(message.text)
    except ValueError:
        await message.answer(t(lang, "bad_value"))
        return
    if shift is None:
        await state.clear()
        return
    new_dt = datetime.combine(shift.work_date, new_t)
    old_in, old_out = shift.check_in, shift.check_out
    cin = new_dt if data["field"] == "cin" else shift.check_in
    cout = new_dt if data["field"] == "cout" else shift.check_out
    if cout is not None and cout <= cin:
        await message.answer(t(lang, "bad_order"))
        return
    shift.check_in, shift.check_out = cin, cout
    if cout is not None:
        shift.status = "closed"
    shift.corrected = True
    st = await load_settings(session)
    await attendance_service.recalc_shift(session, shift, shift.employee, st)
    await q.add_audit(session, message.from_user.id, "shift_correct", "shift", shift.id, shift.btp_id,
                      employee=shift.employee.full_name, field=data["field"],
                      old_in=fmt_dt(old_in), old_out=fmt_dt(old_out),
                      new_in=fmt_dt(shift.check_in), new_out=fmt_dt(shift.check_out))
    await attendance_service.enqueue_shift_sync(session, shift)
    await state.clear()
    await message.answer(shift_card(shift, lang), reply_markup=kb.correct_shift_kb(lang, shift.id))


@router.callback_query(F.data.startswith("cph:"))
async def correct_photos(cb: CallbackQuery, session: AsyncSession, lang: str, scope):
    shift = await _shift(session, int(cb.data.split(":")[1]), scope)
    if shift is None:
        await cb.answer()
        return
    sent = False
    if shift.check_in_photo:
        await cb.message.answer_photo(shift.check_in_photo, caption=t(lang, "photo_in", time=fmt_time(shift.check_in)))
        sent = True
    if shift.check_out_photo:
        await cb.message.answer_photo(shift.check_out_photo, caption=t(lang, "photo_out", time=fmt_time(shift.check_out)))
        sent = True
    for b in await q.get_breaks(session, shift.work_date, shift.work_date, emp_id=shift.employee_id):
        if b.return_photo:
            await cb.message.answer_photo(b.return_photo, caption=t(lang, "photo_break", time=fmt_time(b.ended_at)))
            sent = True
    await cb.answer(None if sent else t(lang, "no_photos"), show_alert=not sent)


@router.callback_query(F.data.startswith("cdel:"))
async def correct_delete_ask(cb: CallbackQuery, session: AsyncSession, lang: str, scope):
    shift_id = int(cb.data.split(":")[1])
    if await _shift(session, shift_id, scope) is None:
        await cb.answer()
        return
    await cb.message.answer(t(lang, "confirm_delete"), reply_markup=kb.confirm_kb(lang, f"cdely:{shift_id}"))
    await cb.answer()


@router.callback_query(F.data.startswith("cdely:"))
async def correct_delete(cb: CallbackQuery, session: AsyncSession, lang: str, scope):
    shift = await _shift(session, int(cb.data.split(":")[1]), scope)
    if shift is None:
        await cb.answer()
        return
    info = dict(employee=shift.employee.full_name, date=shift.work_date, cin=fmt_time(shift.check_in),
                cout=fmt_time(shift.check_out))
    btp_id, shift_id, month = shift.btp_id, shift.id, shift.work_date.strftime("%Y-%m")
    for b in await q.get_breaks(session, shift.work_date, shift.work_date, emp_id=shift.employee_id):
        if b.shift_id == shift_id:
            await q.enqueue_sync(session, btp_id, "break", b.id)
    await session.execute(delete(Break).where(Break.shift_id == shift_id))
    await session.delete(shift)
    await q.add_audit(session, cb.from_user.id, "shift_delete", "shift", shift_id, btp_id, **info)
    await q.enqueue_sync(session, btp_id, "shift", shift_id)
    await q.enqueue_sync(session, btp_id, "monthly", extra=month)
    await safe_edit(cb.message, t(lang, "deleted"))
    await cb.answer()


@router.callback_query(F.data == "noop")
async def noop(cb: CallbackQuery):
    try:
        await cb.message.delete()
    except Exception:  # noqa: BLE001
        pass
    await cb.answer()
