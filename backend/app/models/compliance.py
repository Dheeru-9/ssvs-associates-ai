"""CA Compliance, Tax, Audit, Payroll, and DSC Token ORM models."""

from datetime import date, datetime, timezone
import uuid

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ComplianceDeadline(Base):
    __tablename__ = "compliance_deadlines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("clients.id", ondelete="CASCADE"))
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    period_label: Mapped[str] = mapped_column(String(80), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    assigned_employee_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("employees.id", ondelete="SET NULL")
    )
    filing_status: Mapped[str] = mapped_column(String(30), default="upcoming", nullable=False)
    is_statutory_template: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class ComplianceRecord(Base):
    __tablename__ = "compliance_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    module: Mapped[str] = mapped_column(String(30), nullable=False)
    period_label: Mapped[str] = mapped_column(String(80), nullable=False)
    assessment_or_fy: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="not_started", nullable=False)
    assigned_to: Mapped[str | None] = mapped_column(String(36), ForeignKey("employees.id", ondelete="SET NULL"))
    reviewer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("profiles.id", ondelete="SET NULL"))
    due_date: Mapped[date | None] = mapped_column(Date)
    filed_date: Mapped[date | None] = mapped_column(Date)
    acknowledgement_no: Mapped[str | None] = mapped_column(String(120))
    requires_human_review: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    summary_notes: Mapped[str | None] = mapped_column(Text)
    details_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class TaxRecord(Base):
    __tablename__ = "tax_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    compliance_record_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("compliance_records.id", ondelete="SET NULL")
    )
    tax_type: Mapped[str] = mapped_column(String(40), nullable=False)
    assessment_year: Mapped[str] = mapped_column(String(30), nullable=False)
    period_label: Mapped[str] = mapped_column(String(60), nullable=False)
    gross_income_or_turnover: Mapped[float] = mapped_column(Numeric(15, 2), default=0, nullable=False)
    taxable_amount: Mapped[float] = mapped_column(Numeric(15, 2), default=0, nullable=False)
    tax_payable: Mapped[float] = mapped_column(Numeric(15, 2), default=0, nullable=False)
    tax_paid: Mapped[float] = mapped_column(Numeric(15, 2), default=0, nullable=False)
    itc_claimed: Mapped[float] = mapped_column(Numeric(15, 2), default=0, nullable=False)
    tds_deducted: Mapped[float] = mapped_column(Numeric(15, 2), default=0, nullable=False)
    challan_or_arn: Mapped[str | None] = mapped_column(String(120))
    computation_notes: Mapped[str | None] = mapped_column(Text)
    filing_status: Mapped[str] = mapped_column(String(40), default="draft", nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("profiles.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class AuditRecord(Base):
    __tablename__ = "audit_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    compliance_record_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("compliance_records.id", ondelete="SET NULL")
    )
    audit_type: Mapped[str] = mapped_column(String(40), nullable=False)
    financial_year: Mapped[str] = mapped_column(String(30), nullable=False)
    lead_ca_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("employees.id", ondelete="SET NULL"))
    checklist_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    working_papers_notes: Mapped[str | None] = mapped_column(Text)
    evidence_status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)
    review_status: Mapped[str] = mapped_column(String(40), default="planned", nullable=False)
    report_date: Mapped[date | None] = mapped_column(Date)
    udin_or_ref: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class PayrollRecord(Base):
    __tablename__ = "payroll_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    employee_name: Mapped[str] = mapped_column(String(180), nullable=False)
    employee_code: Mapped[str | None] = mapped_column(String(40))
    pay_period: Mapped[str] = mapped_column(String(40), nullable=False)
    basic_salary: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    hra: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    allowances: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    pf_deduction: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    esi_deduction: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    tds_deduction: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    other_deductions: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    gross_salary: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    net_salary: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("profiles.id", ondelete="SET NULL"))
    payslip_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("documents.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class DSCToken(Base):
    __tablename__ = "dsc_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    client_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("clients.id", ondelete="SET NULL"))
    holder_name: Mapped[str] = mapped_column(String(180), nullable=False)
    entity_name: Mapped[str] = mapped_column(String(220), nullable=False)
    class_type: Mapped[str] = mapped_column(String(60), default="Class 3 (Signing)", nullable=False)
    token_serial: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    safe_location: Mapped[str] = mapped_column(String(120), nullable=False)
    issue_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("profiles.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)
