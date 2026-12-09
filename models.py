"""
SQLAlchemy Async Models
Workshop Performance Reporting System
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime
from typing import Optional, List

from sqlalchemy import (
    BigInteger, Boolean, Date, DateTime, Enum, ForeignKey,
    Integer, Numeric, String, Text, UniqueConstraint, func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# ─── Enums ───────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    admin = "admin"
    manager = "manager"
    supervisor = "supervisor"
    foreman = "foreman"
    viewer = "viewer"


class ActivityCategory(str, enum.Enum):
    tray_ladder = "tray_ladder"
    tray_cover = "tray_cover"
    support_install = "support_install"
    support_prefab = "support_prefab"
    device_inst = "device_inst"
    device_lhd = "device_lhd"
    lighting_fixture = "lighting_fixture"
    tubing = "tubing"
    cable_ele = "cable_ele"
    gland_ele = "gland_ele"
    cable_inst = "cable_inst"
    gland_inst = "gland_inst"
    conduit = "conduit"
    earthing = "earthing"
    other = "other"


class MeasureUnit(str, enum.Enum):
    M = "M"
    MTR = "MTR"
    PCS = "PCS"
    KG = "KG"
    RUN = "RUN"
    LIT = "LIT"


class ReportStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"
    approved = "approved"
    rejected = "rejected"
    closed = "closed"


class AreaCode(str, enum.Enum):
    AREA_04 = "AREA_04"
    AREA_12 = "AREA_12"
    SUBSTATION = "SUBSTATION"
    DIESEL_GENERATOR = "DIESEL_GENERATOR"
    HVAC = "HVAC"
    CABLE_GALLERY = "CABLE_GALLERY"
    OTHER = "OTHER"


# ─── Models ──────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    telegram_id: Mapped[Optional[int]] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    full_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.foreman)
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    reports_created: Mapped[List["DailyReport"]] = relationship(back_populates="creator", foreign_keys="DailyReport.created_by")


class ActivityCatalog(Base):
    __tablename__ = "activity_catalog"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    category: Mapped[ActivityCategory] = mapped_column(Enum(ActivityCategory))
    name_fa: Mapped[str] = mapped_column(String(200))
    name_en: Mapped[Optional[str]] = mapped_column(String(200))
    default_unit: Mapped[MeasureUnit] = mapped_column(Enum(MeasureUnit))
    contract_qty: Mapped[Optional[float]] = mapped_column(Numeric(14, 3))
    unit_weight: Mapped[Optional[float]] = mapped_column(Numeric(10, 4))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=100)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    entries: Mapped[List["WorkEntry"]] = relationship(back_populates="catalog")


class DailyReport(Base):
    __tablename__ = "daily_reports"
    __table_args__ = (UniqueConstraint("report_date", "shift"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_no: Mapped[str] = mapped_column(String(30))
    report_date: Mapped[date] = mapped_column(Date, index=True)
    shift: Mapped[str] = mapped_column(String(20), default="day")
    status: Mapped[ReportStatus] = mapped_column(Enum(ReportStatus), default=ReportStatus.draft)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("users.id"))
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    rejection_note: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    weather: Mapped[Optional[str]] = mapped_column(String(50))
    site_status: Mapped[str] = mapped_column(String(50), default="Active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    creator: Mapped[Optional[User]] = relationship(foreign_keys=[created_by], back_populates="reports_created")
    entries: Mapped[List["WorkEntry"]] = relationship(back_populates="report", cascade="all, delete-orphan")
    manpower: Mapped[List["DailyManpower"]] = relationship(back_populates="report", cascade="all, delete-orphan")
    workers: Mapped[List["WorkerPerformance"]] = relationship(back_populates="report", cascade="all, delete-orphan")


class WorkEntry(Base):
    __tablename__ = "work_entries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("daily_reports.id", ondelete="CASCADE"), index=True)
    catalog_id: Mapped[Optional[int]] = mapped_column(ForeignKey("activity_catalog.id"))
    category: Mapped[ActivityCategory] = mapped_column(Enum(ActivityCategory))
    description: Mapped[Optional[str]] = mapped_column(String(300))
    quantity: Mapped[float] = mapped_column(Numeric(14, 3))
    unit: Mapped[MeasureUnit] = mapped_column(Enum(MeasureUnit))
    area: Mapped[Optional[AreaCode]] = mapped_column(Enum(AreaCode))
    location: Mapped[Optional[str]] = mapped_column(String(150))
    subsystem: Mapped[Optional[str]] = mapped_column(String(50))
    system_type: Mapped[Optional[str]] = mapped_column(String(50))
    remark: Mapped[Optional[str]] = mapped_column(Text)
    is_hand_made: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    report: Mapped[DailyReport] = relationship(back_populates="entries")
    catalog: Mapped[Optional[ActivityCatalog]] = relationship(back_populates="entries")


class ManpowerRole(Base):
    __tablename__ = "manpower_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name_fa: Mapped[str] = mapped_column(String(100))
    name_en: Mapped[Optional[str]] = mapped_column(String(100))
    sort_order: Mapped[int] = mapped_column(Integer, default=100)


class DailyManpower(Base):
    __tablename__ = "daily_manpower"
    __table_args__ = (UniqueConstraint("report_id", "role_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("daily_reports.id", ondelete="CASCADE"))
    role_id: Mapped[int] = mapped_column(ForeignKey("manpower_roles.id"))
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    present_count: Mapped[int] = mapped_column(Integer, default=0)
    note: Mapped[Optional[str]] = mapped_column(String(200))

    report: Mapped[DailyReport] = relationship(back_populates="manpower")
    role: Mapped[ManpowerRole] = relationship()


class WorkerPerformance(Base):
    __tablename__ = "worker_performance"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("daily_reports.id", ondelete="CASCADE"))
    worker_names: Mapped[str] = mapped_column(String(300))
    role_label: Mapped[Optional[str]] = mapped_column(String(100))
    work_item: Mapped[Optional[str]] = mapped_column(String(200))
    reasonable_qty: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    actual_qty: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    location: Mapped[Optional[str]] = mapped_column(String(150))
    obstacles: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    report: Mapped[DailyReport] = relationship(back_populates="workers")

    @property
    def satisfaction_pct(self) -> Optional[float]:
        if self.reasonable_qty and self.reasonable_qty > 0 and self.actual_qty is not None:
            return round((float(self.actual_qty) / float(self.reasonable_qty)) * 100, 1)
        return None
