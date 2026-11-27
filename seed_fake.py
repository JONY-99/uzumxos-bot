import asyncio
from datetime import date, datetime, time

from database.database import session_factory
from database.models import *


async def main():
    async with session_factory() as s:
        b1 = Btp(name='Test BTP — Chilonzor', is_active=True)
        b2 = Btp(name='Test BTP — Yunusobod', is_active=True)
        s.add_all([b1, b2])
        await s.flush()

        s.add_all([
            BtpAdmin(telegram_id=800000001, full_name='Test BTP Admin Chilonzor', btp_id=b1.id, language='uz', is_active=True),
            BtpAdmin(telegram_id=800000002, full_name='Test BTP Admin Yunusobod', btp_id=b2.id, language='uz', is_active=True),
        ])

        e1 = Employee(telegram_id=800000101, full_name='Aliyev Ali', phone='+998901111111', language='uz', status='approved', btp_id=b1.id, work_start=time(10), work_end=time(20), late_grace=10, schedule_start=date(2026,11,22), schedule_first_state='work', approved_at=datetime.now())
        e2 = Employee(telegram_id=800000102, full_name='Valiyeva Dilnoza', phone='+998902222222', language='ru', status='approved', btp_id=b1.id, work_start=time(9), work_end=time(19), late_grace=5, schedule_start=date(2026,11,22), schedule_first_state='work', approved_at=datetime.now())
        e3 = Employee(telegram_id=800000103, full_name='Иванов Иван', phone='+998903333333', language='ru', status='approved', btp_id=b2.id, work_start=time(10), work_end=time(20), late_grace=10, schedule_start=date(2026,11,22), schedule_first_state='off', approved_at=datetime.now())
        e4 = Employee(telegram_id=800000104, full_name='Kutilayotgan Xodim', phone='+998904444444', language='uz', status='pending', btp_id=b1.id)
        s.add_all([e1,e2,e3,e4])
        await s.flush()

        s.add_all([Setting(key=k, value=v) for k,v in {
            'work_start':'10:00','work_end':'20:00','late_grace':'10','break_norm':'15',
            'break_interval_min':'180','schedule_anchor':'22.11.2026','schedule_first_state':'work'
        }.items()])

        sh1 = Shift(employee_id=e1.id, btp_id=b1.id, work_date=date(2026,11,27), check_in=datetime(2026,11,27,10,11), check_out=datetime(2026,11,27,20,40), late_minutes=11, overtime_minutes=40, break_deduction=10, worked_minutes=579, status='closed', cash_ok=True, cash_comment='Kassa summa va hujjatlar mos')
        sh2 = Shift(employee_id=e2.id, btp_id=b1.id, work_date=date(2026,11,26), check_in=datetime(2026,11,26,9,5), check_out=datetime(2026,11,26,19,10), late_minutes=0, overtime_minutes=10, break_deduction=5, worked_minutes=600, status='closed', cash_ok=False, cash_comment='Kassa 50 000 som kam', corrected=True)
        sh3 = Shift(employee_id=e3.id, btp_id=b2.id, work_date=date(2026,11,27), check_in=datetime(2026,11,27,10,15), late_minutes=5, overtime_minutes=0, break_deduction=0, worked_minutes=0, status='open')
        s.add_all([sh1,sh2,sh3])
        await s.flush()

        s.add_all([
            Break(shift_id=sh1.id, employee_id=e1.id, status='finished', requested_at=datetime(2026,11,27,14), decided_at=datetime(2026,11,27,14,1), started_at=datetime(2026,11,27,14,5), ended_at=datetime(2026,11,27,14,30), duration_minutes=25, deduction_minutes=10),
            Break(shift_id=sh3.id, employee_id=e3.id, status='active', requested_at=datetime(2026,11,27,14), decided_at=datetime(2026,11,27,14,1), started_at=datetime(2026,11,27,14,5)),
            LeaveRequest(employee_id=e1.id, btp_id=b1.id, day=date(2026,11,28), comment='Oilaviy test ariza', status='pending'),
            LeaveRequest(employee_id=e2.id, btp_id=b1.id, day=date(2026,11,29), comment='Tibbiy ko rik', status='approved', decided_at=datetime.now(), decided_by=800000001),
            AuditLog(actor_id=800000001, action='seed_demo', entity='system', btp_id=b1.id, details='Demo ma lumotlar qosildi'),
            SentReminder(employee_id=e1.id, day=date(2026,11,27), kind='checkout'),
        ])
        await s.flush()

        lr = (await s.execute(__import__('sqlalchemy').select(LeaveRequest).where(LeaveRequest.employee_id==e2.id))).scalar_one()
        s.add(ScheduleOverride(employee_id=e2.id, day=date(2026,11,29), state='off', kind='leave', leave_id=lr.id))
        await s.commit()

asyncio.run(main())
