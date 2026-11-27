"""PostgreSQL ma'lumotlar bazasi strukturasi. Barcha DateTime maydonlari Asia/Tashkent (naive)."""
from __future__ import annotations

from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import (BigInteger, Boolean, Date, DateTime, ForeignKey, Index, Integer,
                        String, Text, Time, UniqueConstraint)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from utils.time_utils import now_local


class Base(DeclarativeBase):
    pass


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(255))


class Btp(Base):
    __tablename__ = "btps"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    spreadsheet_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)


class Employee(Base):
    __tablename__ = "employees"
    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    phone: Mapped[str] = mapped_column(String(32))
    language: Mapped[str] = mapped_column(String(2), default="uz")
    # pending | approved | rejected | blocked
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    btp_id: Mapped[Optional[int]] = mapped_column(ForeignKey("btps.id"), nullable=True)
    # Shaxsiy ish vaqti (None bo'lsa umumiy sozlama ishlatiladi)
    work_start: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    work_end: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    late_grace: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # 2/2 grafik: boshlanish sanasi va shu kundagi holat (work | off)
    schedule_start: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    schedule_first_state: Mapped[str] = mapped_column(String(8), default="work")
    # Surat kutilayotgan amal: checkin | checkout | break_return (qayta ishga tushganda tiklanadi)
    pending_action: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    pending_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON (kassa izohi, javob sanasi ...)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    btp: Mapped[Optional[Btp]] = relationship(lazy="joined")


class Shift(Base):
    __tablename__ = "shifts"
    __table_args__ = (UniqueConstraint("employee_id", "work_date", name="uq_shift_employee_date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    btp_id: Mapped[Optional[int]] = mapped_column(ForeignKey("btps.id"), nullable=True, index=True)
    work_date: Mapped[date] = mapped_column(Date, index=True)
    check_in: Mapped[datetime] = mapped_column(DateTime)
    check_in_photo: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    check_out: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    check_out_photo: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    late_minutes: Mapped[int] = mapped_column(Integer, default=0)
    overtime_minutes: Mapped[int] = mapped_column(Integer, default=0)
    break_deduction: Mapped[int] = mapped_column(Integer, default=0)
    worked_minutes: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(8), default="open")  # open | closed
    cash_ok: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)  # ketishda kassa to'g'rimi
    cash_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)

    employee: Mapped[Employee] = relationship(lazy="joined")
    btp: Mapped[Optional[Btp]] = relationship(lazy="joined")


class Break(Base):
    __tablename__ = "breaks"
    id: Mapped[int] = mapped_column(primary_key=True)
    shift_id: Mapped[int] = mapped_column(ForeignKey("shifts.id"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    # pending | approved | rejected | active | finished | cancelled
    status: Mapped[str] = mapped_column(String(10), default="pending", index=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    return_photo: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=0)
    deduction_minutes: Mapped[int] = mapped_column(Integer, default=0)
    overrun_notified: Mapped[bool] = mapped_column(Boolean, default=False)

    shift: Mapped[Shift] = relationship(lazy="joined")
    employee: Mapped[Employee] = relationship(lazy="joined")


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_local, index=True)
    actor_id: Mapped[int] = mapped_column(BigInteger, default=0)  # Telegram ID (0 = tizim)
    action: Mapped[str] = mapped_column(String(48))
    entity: Mapped[str] = mapped_column(String(32))
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    btp_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    details: Mapped[str] = mapped_column(Text, default="")


class SyncItem(Base):
    """Google Sheets sinxronizatsiya navbati."""
    __tablename__ = "sync_queue"
    __table_args__ = (Index("ix_sync_status_next", "status", "next_try_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    btp_id: Mapped[int] = mapped_column(Integer, index=True)
    kind: Mapped[str] = mapped_column(String(16))  # employee|shift|break|audit|monthly|schedule
    ref_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    extra: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(8), default="pending")  # pending | done | failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    next_try_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)


class SentReminder(Base):
    """Eslatmalar takrorlanmasligi uchun (qayta ishga tushganda ham)."""
    __tablename__ = "sent_reminders"
    __table_args__ = (UniqueConstraint("employee_id", "day", "kind", name="uq_reminder"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(Integer, index=True)
    day: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(16))


class BtpAdmin(Base):
    """BTP egasi (admin). Bir kishi bir nechta BTPga biriktirilishi mumkin (har biri alohida qator)."""
    __tablename__ = "btp_admins"
    __table_args__ = (UniqueConstraint("telegram_id", "btp_id", name="uq_btp_admin"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    btp_id: Mapped[int] = mapped_column(ForeignKey("btps.id"))
    language: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)  # None = hali tanlanmagan
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)

    btp: Mapped[Btp] = relationship(lazy="joined")


class ScheduleOverride(Base):
    """Grafikdan istisno: javob berilgan kun (off) yoki sherigi o'rniga ish kuni (work)."""
    __tablename__ = "schedule_overrides"
    __table_args__ = (UniqueConstraint("employee_id", "day", name="uq_override"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    day: Mapped[date] = mapped_column(Date, index=True)
    state: Mapped[str] = mapped_column(String(8))   # work | off
    kind: Mapped[str] = mapped_column(String(8))    # leave | cover
    leave_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class LeaveRequest(Base):
    """Xodimning "javob so'rash" arizasi."""
    __tablename__ = "leave_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    btp_id: Mapped[Optional[int]] = mapped_column(ForeignKey("btps.id"), nullable=True, index=True)
    day: Mapped[date] = mapped_column(Date, index=True)
    comment: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(10), default="pending", index=True)  # pending|approved|rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    decided_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    cover_employee_id: Mapped[Optional[int]] = mapped_column(ForeignKey("employees.id"), nullable=True)

    employee: Mapped[Employee] = relationship(foreign_keys=[employee_id], lazy="joined")
    cover: Mapped[Optional[Employee]] = relationship(foreign_keys=[cover_employee_id], lazy="joined")
