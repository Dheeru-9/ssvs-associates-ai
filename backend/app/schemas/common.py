"""Core Pydantic validation schemas for SSVS Associates API."""

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=180)
    phone: Optional[str] = Field(default=None, max_length=40)
    password: str = Field(..., min_length=8, max_length=128)
    account_type: str = Field(default="individual_client", pattern="^(individual_client|business_client)$")
    company_name: Optional[str] = Field(default=None, max_length=220)
    pan: Optional[str] = Field(default=None, max_length=20)
    gstin: Optional[str] = Field(default=None, max_length=20)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    phone: Optional[str] = Field(default=None, max_length=40)


class ContactInquiryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=180)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=40)
    company: Optional[str] = Field(default=None, max_length=200)
    service_interest: Optional[str] = Field(default=None, max_length=120)
    message: str = Field(..., min_length=10, max_length=4000)
    website_hp: Optional[str] = Field(default="")  # Honeypot spam field


class DepartmentCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=120)
    description: Optional[str] = None


class EmployeeCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=180)
    phone: Optional[str] = Field(default=None, max_length=40)
    password: str = Field(..., min_length=8, max_length=128)
    role_code: str = Field(..., pattern="^(ceo_admin|chartered_accountant|ca_employee|article_assistant)$")
    employee_code: str = Field(..., min_length=2, max_length=40)
    department_id: Optional[str] = None
    designation: str = Field(..., min_length=2, max_length=120)
    icai_membership_no: Optional[str] = Field(default=None, max_length=60)
    joining_date: Optional[date] = None
    leave_balance_days: float = 18.0


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    phone: Optional[str] = None
    role_code: Optional[str] = Field(
        default=None, pattern="^(ceo_admin|chartered_accountant|ca_employee|article_assistant)$"
    )
    department_id: Optional[str] = None
    designation: Optional[str] = None
    icai_membership_no: Optional[str] = None
    leave_balance_days: Optional[float] = None
    is_active: Optional[bool] = None


class ClientCreate(BaseModel):
    client_code: str = Field(..., min_length=2, max_length=40)
    client_type: str = Field(..., pattern="^(individual|business)$")
    display_name: str = Field(..., min_length=2, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    pan: Optional[str] = Field(default=None, max_length=20)
    aadhaar_masked: Optional[str] = Field(default=None, max_length=20)
    gstin: Optional[str] = Field(default=None, max_length=20)
    tan: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    category: str = "General"
    onboarding_status: str = Field(default="pending", pattern="^(pending|in_progress|completed)$")
    assigned_ca_id: Optional[str] = None
    notes: Optional[str] = None
    # Optional login account creation for the client
    create_portal_user: bool = False
    portal_password: Optional[str] = Field(default=None, min_length=8)
    # Optional business company details
    legal_name: Optional[str] = None
    cin: Optional[str] = None
    entity_type: Optional[str] = "Private Limited"
    roc_jurisdiction: Optional[str] = None


class ClientUpdate(BaseModel):
    display_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    pan: Optional[str] = None
    gstin: Optional[str] = None
    tan: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    category: Optional[str] = None
    onboarding_status: Optional[str] = Field(default=None, pattern="^(pending|in_progress|completed)$")
    status: Optional[str] = Field(default=None, pattern="^(active|inactive|onboarding|archived)$")
    assigned_ca_id: Optional[str] = None
    checklist_json: Optional[List[Dict[str, Any]]] = None
    notes: Optional[str] = None


class ClientAssignmentCreate(BaseModel):
    employee_id: str
    assignment_role: str = Field(default="staff", pattern="^(lead_ca|staff|article)$")


class ClientContactCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=180)
    designation: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    din: Optional[str] = None
    is_primary: bool = False
    is_authorized_signatory: bool = False


class DocumentUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    folder_path: Optional[str] = None
    category_id: Optional[str] = None
    description: Optional[str] = None
    is_client_visible: Optional[bool] = None


class DocumentReviewRequest(BaseModel):
    status: str = Field(..., pattern="^(pending_review|approved|rejected|archived)$")
    review_notes: Optional[str] = None


class TaskCreate(BaseModel):
    client_id: Optional[str] = None
    title: str = Field(..., min_length=2, max_length=240)
    description: Optional[str] = None
    task_type: str = "general"
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")
    status: str = Field(
        default="not_started",
        pattern="^(not_started|in_progress|pending_review|completed|on_hold|overdue)$",
    )
    assigned_to: Optional[str] = None
    due_date: Optional[date] = None
    attachment_document_id: Optional[str] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    task_type: Optional[str] = None
    priority: Optional[str] = Field(default=None, pattern="^(low|medium|high|urgent)$")
    status: Optional[str] = Field(
        default=None,
        pattern="^(not_started|in_progress|pending_review|completed|on_hold|overdue)$",
    )
    assigned_to: Optional[str] = None
    due_date: Optional[date] = None
    review_notes: Optional[str] = None
    attachment_document_id: Optional[str] = None


class TaskCommentCreate(BaseModel):
    comment: str = Field(..., min_length=1, max_length=4000)
    is_internal: bool = True


class ComplianceRecordCreate(BaseModel):
    client_id: str
    module: str = Field(..., pattern="^(income_tax|gst|tds|audit|mca_roc|payroll)$")
    period_label: str = Field(..., min_length=1, max_length=80)
    assessment_or_fy: str = Field(..., min_length=1, max_length=40)
    status: str = Field(
        default="not_started",
        pattern="^(not_started|collecting_docs|in_preparation|pending_review|approved|filed|rejected)$",
    )
    assigned_to: Optional[str] = None
    due_date: Optional[date] = None
    filed_date: Optional[date] = None
    acknowledgement_no: Optional[str] = None
    summary_notes: Optional[str] = None
    details_json: Dict[str, Any] = Field(default_factory=dict)


class ComplianceRecordUpdate(BaseModel):
    status: Optional[str] = Field(
        default=None,
        pattern="^(not_started|collecting_docs|in_preparation|pending_review|approved|filed|rejected)$",
    )
    assigned_to: Optional[str] = None
    due_date: Optional[date] = None
    filed_date: Optional[date] = None
    acknowledgement_no: Optional[str] = None
    summary_notes: Optional[str] = None
    details_json: Optional[Dict[str, Any]] = None


class TaxRecordCreate(BaseModel):
    client_id: str
    tax_type: str = Field(..., pattern="^(income_tax|gst_gstr1|gst_gstr3b|gst_reconciliation|tds)$")
    assessment_year: str
    period_label: str
    gross_income_or_turnover: float = 0
    taxable_amount: float = 0
    tax_payable: float = 0
    tax_paid: float = 0
    itc_claimed: float = 0
    tds_deducted: float = 0
    challan_or_arn: Optional[str] = None
    computation_notes: Optional[str] = None
    filing_status: str = "draft"
    due_date: Optional[date] = None


class AuditRecordCreate(BaseModel):
    client_id: str
    audit_type: str = Field(..., pattern="^(statutory|tax_audit|internal|gst_audit|stock_audit)$")
    financial_year: str
    lead_ca_id: Optional[str] = None
    checklist_json: List[Dict[str, Any]] = Field(default_factory=list)
    working_papers_notes: Optional[str] = None
    evidence_status: str = "pending"
    review_status: str = Field(
        default="planned",
        pattern="^(planned|fieldwork|working_papers_ready|pending_ca_review|approved|report_issued)$",
    )
    report_date: Optional[date] = None
    udin_or_ref: Optional[str] = None


class PayrollRecordCreate(BaseModel):
    client_id: str
    employee_name: str
    employee_code: Optional[str] = None
    pay_period: str
    basic_salary: float = Field(..., ge=0)
    hra: float = Field(default=0, ge=0)
    allowances: float = Field(default=0, ge=0)
    pf_deduction: float = Field(default=0, ge=0)
    esi_deduction: float = Field(default=0, ge=0)
    tds_deduction: float = Field(default=0, ge=0)
    other_deductions: float = Field(default=0, ge=0)


class DSCTokenCreate(BaseModel):
    client_id: Optional[str] = None
    holder_name: str = Field(..., min_length=2, max_length=180)
    entity_name: str = Field(..., min_length=2, max_length=220)
    class_type: str = "Class 3 (Signing)"
    token_serial: str = Field(..., min_length=2, max_length=80)
    safe_location: str = Field(..., min_length=2, max_length=120)
    issue_date: Optional[date] = None
    expiry_date: date
    notes: Optional[str] = None


class DeadlineCreate(BaseModel):
    client_id: Optional[str] = None
    category: str = Field(..., pattern="^(income_tax|gst|tds|audit|mca_roc|payroll|other)$")
    title: str = Field(..., min_length=2, max_length=220)
    description: Optional[str] = None
    period_label: str
    due_date: date
    assigned_employee_id: Optional[str] = None
    filing_status: str = Field(
        default="upcoming",
        pattern="^(upcoming|in_progress|pending_review|filed|overdue|not_applicable)$",
    )
    is_statutory_template: bool = False


class DeadlineUpdate(BaseModel):
    filing_status: Optional[str] = Field(
        default=None,
        pattern="^(upcoming|in_progress|pending_review|filed|overdue|not_applicable)$",
    )
    due_date: Optional[date] = None
    assigned_employee_id: Optional[str] = None
    description: Optional[str] = None


class InvoiceItemCreate(BaseModel):
    description: str = Field(..., min_length=2, max_length=500)
    sac_code: str = "998221"
    quantity: float = Field(default=1, gt=0)
    unit_price: float = Field(..., ge=0)


class InvoiceCreate(BaseModel):
    client_id: str
    issue_date: date
    due_date: date
    cgst_rate: float = Field(default=9.0, ge=0, le=28)
    sgst_rate: float = Field(default=9.0, ge=0, le=28)
    igst_rate: float = Field(default=0.0, ge=0, le=28)
    notes: Optional[str] = None
    items: List[InvoiceItemCreate] = Field(..., min_length=1)


class PaymentCreate(BaseModel):
    payment_date: date
    amount: float = Field(..., gt=0)
    payment_mode: str = Field(default="bank_transfer", max_length=40)
    reference_number: Optional[str] = None
    notes: Optional[str] = None


class ClientRequestCreate(BaseModel):
    client_id: Optional[str] = None
    request_type: str = Field(
        default="query",
        pattern="^(document_request|query|service_request|notice_assistance|general)$",
    )
    subject: str = Field(..., min_length=2, max_length=220)
    description: str = Field(..., min_length=5, max_length=4000)
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")


class ClientRequestUpdate(BaseModel):
    status: str = Field(..., pattern="^(open|in_progress|waiting_on_client|resolved|closed)$")
    assigned_to: Optional[str] = None


class MessageCreate(BaseModel):
    client_id: str
    request_id: Optional[str] = None
    task_id: Optional[str] = None
    body: str = Field(..., min_length=1, max_length=4000)
    is_internal_note: bool = False


class SettingUpdateRequest(BaseModel):
    value_json: Any
    description: Optional[str] = None
    is_public: Optional[bool] = None


class ChatQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)


class TimestampSchema(BaseModel):
    created_at: datetime
    updated_at: Optional[datetime] = None
