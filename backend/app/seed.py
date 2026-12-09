"""Idempotent seed script for roles, categories, settings, statutory calendar, and optional demo accounts."""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from .config import get_settings
from .models.billing import Invoice, InvoiceItem
from .models.client import Client, ClientAssignment, Company
from .models.compliance import ComplianceDeadline, ComplianceRecord, DSCToken
from .models.document import DocumentCategory
from .models.system import SystemSetting
from .models.task import Task
from .models.user import Department, Employee, LocalCredential, Permission, Profile, Role
from .services.security import hash_password


def seed_defaults(db: Session) -> None:
    """Seed core reference data (roles, permissions, categories, departments, public settings)."""
    roles_data = [
        ("ceo_admin", "CEO / Super Administrator", "Full firm governance, user & permission control, financial oversight, and audit logs.", True),
        ("chartered_accountant", "Chartered Accountant", "Assigned client management, tax/audit review, approvals, and client communication.", True),
        ("ca_employee", "CA Employee", "Task execution, document organization, working paper preparation, and compliance tracking.", True),
        ("article_assistant", "Article Assistant / CA Student", "Assisted working papers, document preparation, and assigned compliance tasks under supervision.", True),
        ("individual_client", "Individual Client", "Personal tax vault, document upload/download, compliance status, requests, and invoices.", False),
        ("business_client", "Business / Corporate Client", "Company profile, GST/TDS/Audit/MCA documents, compliance calendar, requests, and invoices.", False),
    ]
    for code, name, desc, is_internal in roles_data:
        if not db.query(Role).filter(Role.code == code).first():
            db.add(Role(code=code, name=name, description=desc, is_internal=is_internal))

    perms_data = [
        ("firm:manage_settings", "admin", "Manage firm settings and public branding"),
        ("firm:view_audit_logs", "admin", "View system audit logs"),
        ("employees:manage", "employees", "Create, edit, activate/deactivate employees"),
        ("clients:create_edit", "clients", "Create and edit client profiles"),
        ("documents:upload", "documents", "Upload documents for authorized clients"),
        ("documents:review", "documents", "Approve or reject submitted documents"),
        ("tasks:review", "tasks", "Approve or reject completed tasks"),
        ("billing:manage", "billing", "Create invoices and record payments"),
    ]
    for code, module, desc in perms_data:
        if not db.query(Permission).filter(Permission.code == code).first():
            db.add(Permission(code=code, module=module, description=desc))

    categories = [
        ("pan", "PAN", "Permanent Account Number cards and verification records", 1),
        ("aadhaar", "Aadhaar", "Masked Aadhaar KYC documents", 2),
        ("gst_certificates", "GST Certificates", "GST registration certificates and amendments", 3),
        ("bank_statements", "Bank Statements", "Monthly/annual bank statements for reconciliation", 4),
        ("income_tax", "Income Tax Documents", "ITR acknowledgements, computations, AIS/TIS, 26AS", 5),
        ("form_16", "Form 16", "Form 16 / 16A TDS certificates", 6),
        ("tds_documents", "TDS Documents", "TDS challans, Form 24Q/26Q/27Q returns", 7),
        ("financial_statements", "Financial Statements", "Balance Sheet, Profit & Loss, Trial Balance", 8),
        ("audit_documents", "Audit Documents", "Audit working papers, 3CD/3CA/3CB reports, evidence", 9),
        ("invoices", "Invoices", "Tax invoices, credit/debit notes, expense bills", 10),
        ("company_registration", "Company Registration Documents", "COI, MOA, AOA, LLP Agreement, Partnership Deed", 11),
        ("mca_roc", "MCA/ROC Documents", "AOC-4, MGT-7, DIR-3 KYC, board resolutions", 12),
        ("agreements", "Agreements", "Engagement letters, contracts, lease & vendor agreements", 13),
        ("other", "Other Documents", "Miscellaneous supporting documents", 14),
    ]
    for code, name, desc, order in categories:
        if not db.query(DocumentCategory).filter(DocumentCategory.code == code).first():
            db.add(DocumentCategory(code=code, name=name, description=desc, sort_order=order))

    depts = [
        ("DIRECT_TAX", "Direct Taxation & ITR", "Income tax advisory, computation, and return preparation"),
        ("INDIRECT_TAX", "GST & Indirect Tax", "GST registrations, GSTR-1/3B tracking, and ITC reconciliation"),
        ("AUDIT_ASSURANCE", "Audit & Assurance", "Statutory audits, tax audits, and internal control reviews"),
        ("CORPORATE_ROC", "MCA / ROC & Advisory", "Company registrations, ROC filings, and corporate advisory"),
    ]
    for code, name, desc in depts:
        if not db.query(Department).filter(Department.code == code).first():
            db.add(Department(code=code, name=name, description=desc))

    default_settings = [
        (
            "firm_profile",
            {
                "firm_name": "SSVS Associates",
                "tagline": "Chartered Accountants & Tax Advisory Suite",
                "verification_notice": "Firm details are configurable by CEO Administrator in System Settings.",
                "head_office": "111, Aditya Trade Centre, Ameerpet, Hyderabad - 500038 (Verify / Edit in Admin Settings)",
                "branch_office": "Branch Office Address — Configurable in Admin Settings",
                "email": "contact@ssvsassociates.example.com",
                "phone": "+91 98765 43210",
                "whatsapp_number": "919876543210",
                "gstin": "36AABFS0000A1Z5",
                "icai_frn": "FRN-CONFIGURABLE",
                "office_hours": "Mon - Sat: 9:30 AM to 6:30 PM IST",
                "map_embed_note": "Office map coordinates configurable via Admin Settings",
            },
            "Editable corporate identity and office contact information",
            True,
        ),
        (
            "firm_services",
            [
                {"slug": "income-tax", "name": "Income Tax Services", "confirmed": True, "category": "Direct Tax", "summary": "ITR preparation, tax computations, AIS/26AS verification, and notice assistance."},
                {"slug": "gst-services", "name": "GST Services", "confirmed": True, "category": "Indirect Tax", "summary": "GST registration, GSTR-1 & GSTR-3B preparation, ITC matching, and annual compliance."},
                {"slug": "tax-planning", "name": "Tax Planning", "confirmed": True, "category": "Direct Tax", "summary": "Structured personal and corporate tax optimization within statutory law."},
                {"slug": "tax-auditing", "name": "Tax Auditing", "confirmed": True, "category": "Audit", "summary": "Section 44AB tax audit working papers and Form 3CD preparation."},
                {"slug": "internal-auditing", "name": "Internal Auditing", "confirmed": True, "category": "Audit", "summary": "Internal control evaluation, process audits, and risk reporting."},
                {"slug": "statutory-auditing", "name": "Statutory Auditing", "confirmed": True, "category": "Audit", "summary": "Statutory audit execution, financial statement verification, and schedules."},
                {"slug": "accounting-bookkeeping", "name": "Accounting & Bookkeeping", "confirmed": True, "category": "Accounting", "summary": "Monthly books maintenance, reconciliations, and MIS statements."},
                {"slug": "tds-compliance", "name": "TDS Compliance", "confirmed": True, "category": "Direct Tax", "summary": "Monthly challan tracking, Form 24Q/26Q/27Q preparation, and Form 16/16A."},
                {"slug": "payroll-services", "name": "Payroll Services", "confirmed": False, "category": "Configurable", "summary": "Salary structuring, PF/ESI/TDS computation tracking, and payslip workflow (confirm offering)."},
                {"slug": "company-registration", "name": "Company Registration", "confirmed": True, "category": "Corporate", "summary": "Private Limited, LLP, OPC, and Partnership incorporation documentation."},
                {"slug": "mca-roc-compliance", "name": "MCA & ROC Compliance", "confirmed": True, "category": "Corporate", "summary": "Annual AOC-4, MGT-7, DIR-3 KYC, and statutory register tracking."},
                {"slug": "business-advisory", "name": "Business Advisory", "confirmed": False, "category": "Configurable", "summary": "Entity structuring, feasibility reviews, and advisory (confirm offering)."},
                {"slug": "financial-consulting", "name": "Financial Consulting", "confirmed": False, "category": "Configurable", "summary": "Budgeting, cash flow planning, and virtual CFO support (confirm offering)."},
                {"slug": "compliance-management", "name": "Compliance Management", "confirmed": True, "category": "Governance", "summary": "Centralized statutory due-date tracking, DSC custody, and review workflows."},
            ],
            "Public service offerings (confirmed vs configurable)",
            True,
        ),
        (
            "firm_team",
            [
                {"name": "Managing Partner (Configurable)", "designation": "FCA, Managing Partner", "specialization": "Statutory Audit & Corporate Advisory", "confirmed": False},
                {"name": "Senior Tax Partner (Configurable)", "designation": "FCA, Direct & Indirect Tax", "specialization": "Income Tax, GST & Appellate Representation", "confirmed": False},
                {"name": "Audit & Assurance Lead (Configurable)", "designation": "ACA, Audit Manager", "specialization": "Tax Audits, Internal Audits & Risk Controls", "confirmed": False},
            ],
            "Team profiles configurable via Admin Settings",
            True,
        ),
    ]
    for key, val, desc, is_pub in default_settings:
        if not db.query(SystemSetting).filter(SystemSetting.key == key).first():
            db.add(SystemSetting(key=key, value_json=val, description=desc, is_public=is_pub))

    # Statutory calendar templates
    if db.query(ComplianceDeadline).filter(ComplianceDeadline.is_statutory_template.is_(True)).count() == 0:
        today = date.today()
        templates = [
            ("gst", "GSTR-1 Outward Supplies Return", "Monthly outward supplies tracking (due date configurable per notification).", "Monthly", today + timedelta(days=5)),
            ("gst", "GSTR-3B Summary Return & Payment", "Monthly summary return and ITC reconciliation.", "Monthly", today + timedelta(days=14)),
            ("tds", "TDS Challan 281 Deposit", "Monthly deposit of TDS deducted for the preceding month.", "Monthly", today + timedelta(days=10)),
            ("income_tax", "Advance Tax Instalment Review", "Quarterly advance tax computation and challan verification.", "Quarterly", today + timedelta(days=20)),
            ("mca_roc", "Annual ROC AOC-4 / MGT-7 Review", "Annual financial statement & return compliance tracking.", "Annual", today + timedelta(days=45)),
        ]
        for cat, title, desc, period, due in templates:
            db.add(
                ComplianceDeadline(
                    category=cat,
                    title=title,
                    description=desc,
                    period_label=period,
                    due_date=due,
                    filing_status="upcoming",
                    is_statutory_template=True,
                )
            )

    db.flush()

    # Demo evaluation accounts only when DEMO_MODE=true and no users exist yet
    settings = get_settings()
    if settings.demo_mode and settings.app_env.lower() != "production" and db.query(Profile).count() == 0:
        _seed_demo_practice_data(db)

    db.commit()


def _seed_demo_practice_data(db: Session) -> None:
    """Create initial evaluation accounts for all 6 roles and linked practice records."""
    dept_tax = db.query(Department).filter(Department.code == "DIRECT_TAX").first()
    dept_audit = db.query(Department).filter(Department.code == "AUDIT_ASSURANCE").first()

    def _mk_user(email: str, name: str, role: str, password: str, phone: str) -> Profile:
        p = Profile(email=email, full_name=name, phone=phone, role_code=role, is_active=True)
        db.add(p)
        db.flush()
        db.add(LocalCredential(profile_id=p.id, password_hash=hash_password(password)))
        return p

    ceo_p = _mk_user("ceo@ssvs-demo.com", "S. V. Sharma (Managing Partner)", "ceo_admin", "SsvsAdmin@2026", "+91 98765 00001")
    ca_p = _mk_user("ca@ssvs-demo.com", "Ananya Rao, FCA", "chartered_accountant", "SsvsCa@2026", "+91 98765 00002")
    emp_p = _mk_user("employee@ssvs-demo.com", "Karthik Verma", "ca_employee", "SsvsStaff@2026", "+91 98765 00003")
    art_p = _mk_user("article@ssvs-demo.com", "Meera Nair (Article)", "article_assistant", "SsvsArticle@2026", "+91 98765 00004")
    ind_p = _mk_user("individual@ssvs-demo.com", "Rohan Deshmukh", "individual_client", "SsvsClient@2026", "+91 98765 00005")
    biz_p = _mk_user("business@ssvs-demo.com", "Acme Synthetics Pvt Ltd", "business_client", "SsvsBiz@2026", "+91 98765 00006")

    ceo_emp = Employee(profile_id=ceo_p.id, employee_code="SSVS-EMP-001", department_id=dept_audit.id if dept_audit else None, designation="Managing Partner / CEO", icai_membership_no="FCA-201001")
    ca_emp = Employee(profile_id=ca_p.id, employee_code="SSVS-EMP-002", department_id=dept_tax.id if dept_tax else None, designation="Senior Chartered Accountant", icai_membership_no="FCA-214552")
    staff_emp = Employee(profile_id=emp_p.id, employee_code="SSVS-EMP-003", department_id=dept_tax.id if dept_tax else None, designation="Senior Tax Executive")
    art_emp = Employee(profile_id=art_p.id, employee_code="SSVS-EMP-004", department_id=dept_audit.id if dept_audit else None, designation="Article Assistant")
    db.add_all([ceo_emp, ca_emp, staff_emp, art_emp])
    db.flush()

    c_ind = Client(
        client_code="SSVS-IND-0001",
        client_type="individual",
        display_name="Rohan Deshmukh",
        primary_profile_id=ind_p.id,
        pan="ABCPD1234E",
        aadhaar_masked="XXXX-XXXX-4321",
        email=ind_p.email,
        phone=ind_p.phone,
        city="Hyderabad",
        state="Telangana",
        category="Salaried & Capital Gains",
        onboarding_status="completed",
        assigned_ca_id=ca_emp.id,
        checklist_json=[{"item": "PAN & Aadhaar KYC", "completed": True}, {"item": "Form 16", "completed": True}],
    )
    c_biz = Client(
        client_code="SSVS-BIZ-0001",
        client_type="business",
        display_name="Acme Synthetics Private Limited",
        primary_profile_id=biz_p.id,
        pan="AAACA1234F",
        gstin="36AAACA1234F1Z5",
        tan="HYDA12345F",
        email=biz_p.email,
        phone=biz_p.phone,
        address="Plot 42, Industrial Estate, Hyderabad",
        city="Hyderabad",
        state="Telangana",
        category="Manufacturing & Exports",
        onboarding_status="completed",
        assigned_ca_id=ca_emp.id,
        checklist_json=[{"item": "COI & MOA/AOA", "completed": True}, {"item": "GST Certificate", "completed": True}],
    )
    db.add_all([c_ind, c_biz])
    db.flush()

    db.add(
        Company(
            client_id=c_biz.id,
            legal_name="Acme Synthetics Private Limited",
            cin="U24100TG2019PTC134210",
            entity_type="Private Limited",
            roc_jurisdiction="ROC Hyderabad",
            gstin=c_biz.gstin,
            tan=c_biz.tan,
            pan=c_biz.pan,
            registered_address=c_biz.address,
        )
    )

    for c in (c_ind, c_biz):
        db.add(ClientAssignment(client_id=c.id, employee_id=ca_emp.id, assignment_role="lead_ca", assigned_by=ceo_p.id))
        db.add(ClientAssignment(client_id=c.id, employee_id=staff_emp.id, assignment_role="staff", assigned_by=ceo_p.id))
        db.add(ClientAssignment(client_id=c.id, employee_id=art_emp.id, assignment_role="article", assigned_by=ceo_p.id))

    today = date.today()
    db.add_all([
        Task(client_id=c_biz.id, title="Verify GSTR-2B vs Purchase Register ITC", task_type="gst", priority="high", status="in_progress", assigned_to=staff_emp.id, created_by=ca_p.id, due_date=today + timedelta(days=6)),
        Task(client_id=c_biz.id, title="Prepare Statutory Audit Working Papers", task_type="audit", priority="medium", status="pending_review", assigned_to=art_emp.id, created_by=ca_p.id, due_date=today + timedelta(days=12)),
        Task(client_id=c_ind.id, title="Review AIS/TIS & Draft ITR Computation", task_type="income_tax", priority="medium", status="not_started", assigned_to=staff_emp.id, created_by=ca_p.id, due_date=today + timedelta(days=15)),
    ])

    db.add_all([
        ComplianceRecord(client_id=c_biz.id, module="gst", period_label="Current Month", assessment_or_fy="FY 2026-27", status="in_preparation", assigned_to=staff_emp.id, due_date=today + timedelta(days=10), summary_notes="Sales register received; ITC reconciliation underway."),
        ComplianceRecord(client_id=c_ind.id, module="income_tax", period_label="Annual ITR", assessment_or_fy="AY 2026-27", status="collecting_docs", assigned_to=staff_emp.id, due_date=today + timedelta(days=30), summary_notes="Awaiting capital gains statement."),
    ])

    db.add_all([
        DSCToken(client_id=c_biz.id, holder_name="R. K. Sharma", entity_name="Acme Synthetics Private Limited", class_type="Class 3 (Combo)", token_serial="HYD-TOK-8812", safe_location="Cabinet A, Locker 02", expiry_date=today + timedelta(days=180), created_by=ceo_p.id),
        DSCToken(client_id=c_biz.id, holder_name="Neha Kulkarni", entity_name="Acme Synthetics Private Limited", class_type="Class 3 (Signing)", token_serial="HYD-TOK-9901", safe_location="Cabinet B, Locker 05", expiry_date=today + timedelta(days=18), created_by=ceo_p.id),
    ])

    inv = Invoice(
        invoice_number=f"SSVS/{today.year}/0001",
        client_id=c_biz.id,
        issue_date=today,
        due_date=today + timedelta(days=15),
        subtotal=25000.0,
        cgst_rate=9.0,
        sgst_rate=9.0,
        igst_rate=0.0,
        cgst_amount=2250.0,
        sgst_amount=2250.0,
        igst_amount=0.0,
        total_amount=29500.0,
        amount_paid=0.0,
        payment_status="issued",
        notes="Quarterly GST & Statutory Retainer Fee",
        created_by=ca_p.id,
    )
    db.add(inv)
    db.flush()
    db.add(InvoiceItem(invoice_id=inv.id, description="GST & Statutory Compliance Retainer", sac_code="998221", quantity=1, unit_price=25000.0, amount=25000.0, sort_order=0))
