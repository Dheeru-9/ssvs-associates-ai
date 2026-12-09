"""CA Practice Modules: Income Tax, GST, TDS, Audit, MCA/ROC, Payroll, DSC Inventory & Compliance Calendar."""

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import (
    INTERNAL_ROLES,
    assert_client_access,
    get_accessible_client_ids,
    get_client_ip,
    get_current_user,
    is_internal_user,
    require_roles,
)
from ..models.compliance import (
    AuditRecord,
    ComplianceDeadline,
    ComplianceRecord,
    DSCToken,
    PayrollRecord,
    TaxRecord,
)
from ..models.user import Profile
from ..schemas.common import (
    AuditRecordCreate,
    ComplianceRecordCreate,
    ComplianceRecordUpdate,
    DSCTokenCreate,
    DeadlineCreate,
    DeadlineUpdate,
    PayrollRecordCreate,
    TaxRecordCreate,
)
from ..services.audit_service import record_activity

router = APIRouter(prefix="/api/compliance", tags=["CA Compliance & DSC"])


# -----------------------------------------------------------------------------
# Compliance Workflow Records (Income Tax, GST, TDS, Audit, MCA/ROC, Payroll)
# -----------------------------------------------------------------------------
@router.get("/records")
def list_compliance_records(
    module: Optional[str] = None,
    client_id: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(ComplianceRecord)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(ComplianceRecord.client_id.in_(accessible))
    if module:
        query = query.filter(ComplianceRecord.module == module)
    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(ComplianceRecord.client_id == client_id)

    rows = query.order_by(ComplianceRecord.updated_at.desc()).limit(200).all()
    return [
        {
            "id": r.id,
            "client_id": r.client_id,
            "module": r.module,
            "period_label": r.period_label,
            "assessment_or_fy": r.assessment_or_fy,
            "status": r.status,
            "assigned_to": r.assigned_to,
            "reviewer_id": r.reviewer_id,
            "due_date": r.due_date.isoformat() if r.due_date else None,
            "filed_date": r.filed_date.isoformat() if r.filed_date else None,
            "acknowledgement_no": r.acknowledgement_no,
            "requires_human_review": r.requires_human_review,
            "summary_notes": r.summary_notes,
            "details_json": r.details_json,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/records", status_code=status.HTTP_201_CREATED)
def create_compliance_record(
    payload: ComplianceRecordCreate,
    request: Request,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    assert_client_access(db, current_user, payload.client_id)
    if payload.status in {"approved", "filed"} and current_user.role_code not in {"ceo_admin", "chartered_accountant"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an authorized Chartered Accountant or CEO can mark statutory records as approved or filed.",
        )

    rec = ComplianceRecord(
        client_id=payload.client_id,
        module=payload.module,
        period_label=payload.period_label,
        assessment_or_fy=payload.assessment_or_fy,
        status=payload.status,
        assigned_to=payload.assigned_to or None,
        reviewer_id=current_user.id if payload.status in {"approved", "filed"} else None,
        due_date=payload.due_date,
        filed_date=payload.filed_date,
        acknowledgement_no=payload.acknowledgement_no,
        requires_human_review=True,
        summary_notes=payload.summary_notes,
        details_json=payload.details_json,
    )
    db.add(rec)
    db.flush()
    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="compliance.created",
        entity_type="compliance_record",
        entity_id=rec.id,
        client_id=rec.client_id,
        details={"module": rec.module, "period": rec.period_label},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "module": rec.module, "status": rec.status, "requires_human_review": rec.requires_human_review}


@router.patch("/records/{record_id}")
def update_compliance_record(
    record_id: str,
    payload: ComplianceRecordUpdate,
    request: Request,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    rec = db.query(ComplianceRecord).filter(ComplianceRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Compliance record not found.")
    assert_client_access(db, current_user, rec.client_id)

    if payload.status in {"approved", "filed", "rejected"} and current_user.role_code not in {
        "ceo_admin",
        "chartered_accountant",
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Final statutory review/approval requires a Chartered Accountant or CEO.",
        )

    for field in ("assigned_to", "due_date", "filed_date", "acknowledgement_no", "summary_notes", "details_json"):
        val = getattr(payload, field)
        if val is not None:
            setattr(rec, field, val)
    if payload.status is not None:
        rec.status = payload.status
        if payload.status in {"approved", "filed", "rejected"}:
            rec.reviewer_id = current_user.id

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="compliance.updated",
        entity_type="compliance_record",
        entity_id=rec.id,
        client_id=rec.client_id,
        details={"status": rec.status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"id": rec.id, "status": rec.status, "reviewer_id": rec.reviewer_id}


# -----------------------------------------------------------------------------
# Tax Computation & Tracking Records (IT / GST / TDS)
# -----------------------------------------------------------------------------
@router.get("/tax")
def list_tax_records(
    client_id: Optional[str] = None,
    tax_type: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(TaxRecord)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(TaxRecord.client_id.in_(accessible))
    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(TaxRecord.client_id == client_id)
    if tax_type:
        query = query.filter(TaxRecord.tax_type == tax_type)

    rows = query.order_by(TaxRecord.created_at.desc()).limit(200).all()
    return [
        {
            "id": r.id,
            "client_id": r.client_id,
            "tax_type": r.tax_type,
            "assessment_year": r.assessment_year,
            "period_label": r.period_label,
            "gross_income_or_turnover": float(r.gross_income_or_turnover),
            "taxable_amount": float(r.taxable_amount),
            "tax_payable": float(r.tax_payable),
            "tax_paid": float(r.tax_paid),
            "itc_claimed": float(r.itc_claimed),
            "tds_deducted": float(r.tds_deducted),
            "challan_or_arn": r.challan_or_arn,
            "computation_notes": r.computation_notes,
            "filing_status": r.filing_status,
            "due_date": r.due_date.isoformat() if r.due_date else None,
        }
        for r in rows
    ]


@router.post("/tax", status_code=status.HTTP_201_CREATED)
def create_tax_record(
    payload: TaxRecordCreate,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    assert_client_access(db, current_user, payload.client_id)
    rec = TaxRecord(**payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "tax_type": rec.tax_type, "filing_status": rec.filing_status}


# -----------------------------------------------------------------------------
# Audit Engagement Records
# -----------------------------------------------------------------------------
@router.get("/audits")
def list_audit_records(
    client_id: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(AuditRecord)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(AuditRecord.client_id.in_(accessible))
    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(AuditRecord.client_id == client_id)

    rows = query.order_by(AuditRecord.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "client_id": r.client_id,
            "audit_type": r.audit_type,
            "financial_year": r.financial_year,
            "lead_ca_id": r.lead_ca_id,
            "checklist_json": r.checklist_json,
            "working_papers_notes": r.working_papers_notes if is_internal_user(current_user) else None,
            "evidence_status": r.evidence_status,
            "review_status": r.review_status,
            "report_date": r.report_date.isoformat() if r.report_date else None,
            "udin_or_ref": r.udin_or_ref,
        }
        for r in rows
    ]


@router.post("/audits", status_code=status.HTTP_201_CREATED)
def create_audit_record(
    payload: AuditRecordCreate,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    assert_client_access(db, current_user, payload.client_id)
    rec = AuditRecord(**payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "audit_type": rec.audit_type, "review_status": rec.review_status}


# -----------------------------------------------------------------------------
# Payroll Records (Restricted: Article Assistants cannot view payroll)
# -----------------------------------------------------------------------------
@router.get("/payroll")
def list_payroll_records(
    client_id: Optional[str] = None,
    current_user: Profile = Depends(
        require_roles("ceo_admin", "chartered_accountant", "ca_employee", "business_client")
    ),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(PayrollRecord)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(PayrollRecord.client_id.in_(accessible))
    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(PayrollRecord.client_id == client_id)

    rows = query.order_by(PayrollRecord.created_at.desc()).limit(200).all()
    return [
        {
            "id": r.id,
            "client_id": r.client_id,
            "employee_name": r.employee_name,
            "employee_code": r.employee_code,
            "pay_period": r.pay_period,
            "basic_salary": float(r.basic_salary),
            "hra": float(r.hra),
            "allowances": float(r.allowances),
            "gross_salary": float(r.gross_salary),
            "net_salary": float(r.net_salary),
            "approval_status": r.approval_status,
        }
        for r in rows
    ]


@router.post("/payroll", status_code=status.HTTP_201_CREATED)
def create_payroll_record(
    payload: PayrollRecordCreate,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant", "ca_employee")),
    db: Session = Depends(get_db),
):
    assert_client_access(db, current_user, payload.client_id)
    gross = round(payload.basic_salary + payload.hra + payload.allowances, 2)
    deductions = round(
        payload.pf_deduction + payload.esi_deduction + payload.tds_deduction + payload.other_deductions, 2
    )
    net = round(max(0.0, gross - deductions), 2)
    rec = PayrollRecord(
        **payload.model_dump(),
        gross_salary=gross,
        net_salary=net,
        approval_status="pending_approval",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "gross_salary": float(rec.gross_salary), "net_salary": float(rec.net_salary), "approval_status": rec.approval_status}


@router.post("/payroll/{payroll_id}/approve")
def approve_payroll_record(
    payroll_id: str,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    rec = db.query(PayrollRecord).filter(PayrollRecord.id == payroll_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found.")
    assert_client_access(db, current_user, rec.client_id)
    rec.approval_status = "approved"
    rec.approved_by = current_user.id
    db.commit()
    return {"id": rec.id, "approval_status": rec.approval_status}


# -----------------------------------------------------------------------------
# DSC Token Inventory (Database-backed replacement of index.html prototype)
# -----------------------------------------------------------------------------
@router.get("/dsc")
def list_dsc_tokens(
    q: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(DSCToken)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(DSCToken.client_id.in_(accessible))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (DSCToken.holder_name.ilike(like))
            | (DSCToken.entity_name.ilike(like))
            | (DSCToken.token_serial.ilike(like))
        )

    today = date.today()
    soon = today + timedelta(days=30)
    rows = query.order_by(DSCToken.expiry_date.asc()).all()
    result = []
    for t in rows:
        computed_status = t.status
        if t.status != "revoked":
            if t.expiry_date < today:
                computed_status = "expired"
            elif t.expiry_date <= soon:
                computed_status = "expires_soon"
            else:
                computed_status = "active"
        result.append(
            {
                "id": t.id,
                "client_id": t.client_id,
                "holder_name": t.holder_name,
                "entity_name": t.entity_name,
                "class_type": t.class_type,
                "token_serial": t.token_serial,
                "safe_location": t.safe_location,
                "expiry_date": t.expiry_date.isoformat(),
                "status": computed_status,
            }
        )
    return result


@router.post("/dsc", status_code=status.HTTP_201_CREATED)
def create_dsc_token(
    payload: DSCTokenCreate,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    if payload.client_id:
        assert_client_access(db, current_user, payload.client_id)
    if db.query(DSCToken).filter(DSCToken.token_serial == payload.token_serial.strip()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="DSC token serial already exists.")

    token = DSCToken(
        client_id=payload.client_id or None,
        holder_name=payload.holder_name.strip(),
        entity_name=payload.entity_name.strip(),
        class_type=payload.class_type,
        token_serial=payload.token_serial.strip(),
        safe_location=payload.safe_location.strip(),
        issue_date=payload.issue_date,
        expiry_date=payload.expiry_date,
        notes=payload.notes,
        created_by=current_user.id,
    )
    db.add(token)
    db.commit()
    db.refresh(token)
    return {
        "id": token.id,
        "holder_name": token.holder_name,
        "entity_name": token.entity_name,
        "token_serial": token.token_serial,
        "expiry_date": token.expiry_date.isoformat(),
    }


# -----------------------------------------------------------------------------
# Compliance Calendar Deadlines
# -----------------------------------------------------------------------------
@router.get("/deadlines")
def list_deadlines(
    category: Optional[str] = None,
    client_id: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(ComplianceDeadline)
    if accessible is not None:
        query = query.filter(
            (ComplianceDeadline.is_statutory_template.is_(True))
            | (ComplianceDeadline.client_id.in_(accessible or ["__NONE__"]))
        )
    if category and category.lower() != "all":
        query = query.filter(ComplianceDeadline.category == category.lower())
    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(ComplianceDeadline.client_id == client_id)

    today = date.today()
    rows = query.order_by(ComplianceDeadline.due_date.asc()).all()
    return [
        {
            "id": d.id,
            "client_id": d.client_id,
            "category": d.category,
            "title": d.title,
            "description": d.description,
            "period_label": d.period_label,
            "due_date": d.due_date.isoformat(),
            "assigned_employee_id": d.assigned_employee_id,
            "filing_status": "overdue" if (d.filing_status != "filed" and d.due_date < today) else d.filing_status,
            "is_statutory_template": d.is_statutory_template,
        }
        for d in rows
    ]


@router.post("/deadlines", status_code=status.HTTP_201_CREATED)
def create_deadline(
    payload: DeadlineCreate,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant", "ca_employee")),
    db: Session = Depends(get_db),
):
    if payload.client_id:
        assert_client_access(db, current_user, payload.client_id)
    d = ComplianceDeadline(**payload.model_dump())
    db.add(d)
    db.commit()
    db.refresh(d)
    return {"id": d.id, "title": d.title, "due_date": d.due_date.isoformat(), "filing_status": d.filing_status}


@router.patch("/deadlines/{deadline_id}")
def update_deadline(
    deadline_id: str,
    payload: DeadlineUpdate,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant", "ca_employee")),
    db: Session = Depends(get_db),
):
    d = db.query(ComplianceDeadline).filter(ComplianceDeadline.id == deadline_id).first()
    if not d:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deadline not found.")
    if d.client_id:
        assert_client_access(db, current_user, d.client_id)
    if payload.filing_status == "filed" and current_user.role_code not in {"ceo_admin", "chartered_accountant"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a Chartered Accountant or CEO can mark a statutory deadline as filed.",
        )

    for field in ("filing_status", "due_date", "assigned_employee_id", "description"):
        val = getattr(payload, field)
        if val is not None:
            setattr(d, field, val)
    db.commit()
    return {"id": d.id, "filing_status": d.filing_status, "due_date": d.due_date.isoformat()}
