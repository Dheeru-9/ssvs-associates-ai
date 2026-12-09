"""Client, company, contact, and assignment ORM models."""

from datetime import date, datetime, timezone
import uuid

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    client_type: Mapped[str] = mapped_column(String(20), nullable=False)  # individual | business
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    primary_profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="SET NULL"), index=True
    )
    pan: Mapped[str | None] = mapped_column(String(20))
    aadhaar_masked: Mapped[str | None] = mapped_column(String(20))
    gstin: Mapped[str | None] = mapped_column(String(20))
    tan: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(40))
    address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(80))
    state: Mapped[str | None] = mapped_column(String(80))
    pincode: Mapped[str | None] = mapped_column(String(20))
    category: Mapped[str] = mapped_column(String(80), default="General", nullable=False)
    onboarding_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    assigned_ca_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    checklist_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    company: Mapped["Company | None"] = relationship("Company", back_populates="client", uselist=False)
    contacts: Mapped[list["ClientContact"]] = relationship("ClientContact", back_populates="client")
    assignments: Mapped[list["ClientAssignment"]] = relationship("ClientAssignment", back_populates="client")


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("clients.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    legal_name: Mapped[str] = mapped_column(String(220), nullable=False)
    trade_name: Mapped[str | None] = mapped_column(String(220))
    cin: Mapped[str | None] = mapped_column(String(40))
    llpin: Mapped[str | None] = mapped_column(String(40))
    entity_type: Mapped[str] = mapped_column(String(80), default="Private Limited", nullable=False)
    incorporation_date: Mapped[date | None] = mapped_column(Date)
    roc_jurisdiction: Mapped[str | None] = mapped_column(String(120))
    gstin: Mapped[str | None] = mapped_column(String(20))
    tan: Mapped[str | None] = mapped_column(String(20))
    pan: Mapped[str | None] = mapped_column(String(20))
    registered_address: Mapped[str | None] = mapped_column(Text)
    authorized_capital: Mapped[float | None] = mapped_column(Numeric(15, 2))
    paid_up_capital: Mapped[float | None] = mapped_column(Numeric(15, 2))
    financial_year_end: Mapped[str] = mapped_column(String(30), default="March 31", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    client: Mapped["Client"] = relationship("Client", back_populates="company")


class ClientContact(Base):
    __tablename__ = "client_contacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="SET NULL"), index=True
    )
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    designation: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(40))
    din: Mapped[str | None] = mapped_column(String(20))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_authorized_signatory: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    client: Mapped["Client"] = relationship("Client", back_populates="contacts")


class ClientAssignment(Base):
    __tablename__ = "client_assignments"
    __table_args__ = (UniqueConstraint("client_id", "employee_id", name="uq_client_employee_assignment"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    employee_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assignment_role: Mapped[str] = mapped_column(String(30), nullable=False)  # lead_ca | staff | article
    assigned_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("profiles.id", ondelete="SET NULL"))
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    client: Mapped["Client"] = relationship("Client", back_populates="assignments")
