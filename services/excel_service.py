from __future__ import annotations

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from services.report_service import Report
from utils.time_utils import fmt_date, fmt_hm, fmt_time

H = {
    "uz": {
        "summary": "Xulosa", "attendance": "Davomat", "breaks": "Tanaffuslar", "absent": "Kelmaganlar",
        "emp": "Xodim", "btp": "BTP", "date": "Sana", "in": "Kelgan", "out": "Ketgan",
        "late": "Kechikish (daq)", "ded": "Tanaffus ayirmasi (daq)", "ot": "Ortiqcha (soat)",
        "worked": "Ishlagan (soat)", "status": "Holat", "planned": "Rejadagi kunlar", "came": "Kelgan",
        "absent_n": "Kelmagan", "late_n": "Kechikish soni", "late_m": "Jami kechikish (daq)",
        "brk_n": "Tanaffuslar soni", "req": "So'ralgan", "start": "Boshlangan", "end": "Qaytgan",
        "dur": "Davomiyligi (daq)", "open": "Ochiq", "closed": "Yopilgan", "total": "JAMI",
        "cash": "Kassa", "cash_note": "Kassa izohi", "cash_ok": "To'g'ri", "cash_bad": "Muammo",
        "pending": "Kutilmoqda", "approved": "Tasdiqlangan", "rejected": "Rad etilgan",
        "active": "Tanaffusda", "finished": "Tugagan", "cancelled": "Bekor qilingan",
    },
    "ru": {
        "summary": "Итого", "attendance": "Посещаемость", "breaks": "Перерывы", "absent": "Прогулы",
        "emp": "Сотрудник", "btp": "БТП", "date": "Дата", "in": "Приход", "out": "Уход",
        "late": "Опоздание (мин)", "ded": "Вычет за перерыв (мин)", "ot": "Переработка (ч)",
        "worked": "Отработано (ч)", "status": "Статус", "planned": "Плановых дней", "came": "Вышел",
        "absent_n": "Не вышел", "late_n": "Опозданий", "late_m": "Всего опозданий (мин)",
        "brk_n": "Перерывов", "req": "Запрошен", "start": "Начат", "end": "Возврат",
        "dur": "Длительность (мин)", "open": "Открыта", "closed": "Закрыта", "total": "ИТОГО",
        "cash": "Касса", "cash_note": "Комментарий по кассе", "cash_ok": "Верно", "cash_bad": "Проблема",
        "pending": "Ожидает", "approved": "Одобрен", "rejected": "Отклонён",
        "active": "На перерыве", "finished": "Завершён", "cancelled": "Отменён",
    },
}
_HEAD_FILL = PatternFill("solid", fgColor="4F46E5")


def _sheet(ws, header: list[str], rows: list[list]) -> None:
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = _HEAD_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r in rows:
        ws.append(r)
    for i, col in enumerate(ws.columns, start=1):
        width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
        ws.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 11), 42)
    ws.freeze_panes = "A2"


def build_excel(r: Report, lang: str = "uz") -> bytes:
    h = H.get(lang, H["uz"])
    wb = Workbook()

    ws = wb.active
    ws.title = h["summary"]
    rows = []
    for s in r.summaries:
        rows.append([s.employee.full_name, s.employee.btp.name if s.employee.btp else "",
                     s.scheduled_days, s.came, s.absent, s.late_count, s.late_minutes,
                     s.break_deduction, round(s.overtime / 60, 2), round(s.worked / 60, 2), s.breaks])
    t = r.totals
    rows.append([h["total"], "", t["scheduled_days"], t["came"], t["absent"], t["late_count"],
                 t["late_minutes"], t["break_deduction"], round(t["overtime"] / 60, 2),
                 round(t["worked"] / 60, 2), t["breaks"]])
    _sheet(ws, [h["emp"], h["btp"], h["planned"], h["came"], h["absent_n"], h["late_n"], h["late_m"],
                h["ded"], h["ot"], h["worked"], h["brk_n"]], rows)
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)

    ws = wb.create_sheet(h["attendance"])
    _sheet(ws, [h["date"], h["emp"], h["btp"], h["in"], h["out"], h["late"], h["ded"], h["ot"],
                h["worked"], h["status"], h["cash"], h["cash_note"]],
           [[fmt_date(s.work_date), s.employee.full_name, s.btp.name if s.btp else "",
             fmt_time(s.check_in), fmt_time(s.check_out), s.late_minutes, s.break_deduction,
             round(s.overtime_minutes / 60, 2), round(s.worked_minutes / 60, 2),
             h["open"] if s.status == "open" else h["closed"],
             "" if s.cash_ok is None else (h["cash_ok"] if s.cash_ok else h["cash_bad"]),
             s.cash_comment or ""] for s in r.shifts])

    ws = wb.create_sheet(h["breaks"])
    _sheet(ws, [h["date"], h["emp"], h["req"], h["start"], h["end"], h["dur"], h["ded"], h["status"]],
           [[fmt_date(b.shift.work_date), b.employee.full_name, fmt_time(b.requested_at),
             fmt_time(b.started_at), fmt_time(b.ended_at), b.duration_minutes, b.deduction_minutes,
             h.get(b.status, b.status)] for b in r.breaks])

    ws = wb.create_sheet(h["absent"])
    _sheet(ws, [h["date"], h["emp"], h["btp"]],
           [[fmt_date(d), e.full_name, e.btp.name if e.btp else ""] for e, d in r.absent])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
