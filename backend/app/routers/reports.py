"""Database-driven Practice Analytics & Reports endpoints (strictly role-scoped)."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_accessible_client_ids, get_current_user, is_internal_user
from ..models.billing import Invoice
from ..models.client import Client
from ..models.compliance import ComplianceRecord
from ..models.document import Document
from ..models.task import Task
from ..models.user import Employee, Profile

router = APIRouter(prefix="/api/reports", tags=["Reports & Analytics"])


@router.get("/summary")
def get_practice_reports(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return real database-driven analytics scoped to the requesting user's role."""
    accessible = get_accessible_client_ids(db, current_user)
    today = date.today()

    def _scope(q, col):
        if accessible is None:
            return q
        if not accessible:
            return q.filter(col == "__NONE__")
        return q.filter(col.in_(accessible))

    clients = _scope(db.query(Client), Client.id).all()
    client_summary = {
        "total": len(clients),
        "individual": sum(1 for c in clients if c.client_type == "individual"),
        "business": sum(1 for c in clients if c.client_type == "business"),
        "active": sum(1 for c in clients if c.status == "active"),
        "onboarding": sum(1 for c in clients if c.onboarding_status != "completed"),
    }

    tasks = _scope(db.query(Task), Task.client_id).all()
    task_summary = {
        "total": len(tasks),
        "not_started": sum(1 for t in tasks if t.status == "not_started"),
        "in_progress": sum(1 for t in tasks if t.status == "in_progress"),
        "pending_review": sum(1 for t in tasks if t.status == "pending_review"),
        "completed": sum(1 for t in tasks if t.status == "completed"),
        "overdue": sum(
            1
            for t in tasks
            if t.status != "completed" and (t.status == "overdue" or (t.due_date is not None and t.due_date < today))
        ),
    }

    docs_q = _scope(db.query(Document).filter(Document.is_deleted.is_(False)), Document.client_id)
    if not is_internal_user(current_user):
        docs_q = docs_q.filter(Document.is_client_visible.is_(True))
    docs = docs_q.all()
    document_summary = {
        "total": len(docs),
        "pending_review": sum(1 for d in docs if d.status in {"uploaded", "pending_review"}),
        "approved": sum(1 for d in docs if d.status == "approved"),
        "rejected": sum(1 for d in docs if d.status == "rejected"),
    }

    comp_records = _scope(db.query(ComplianceRecord), ComplianceRecord.client_id).all()
    compliance_by_module = {}
    for rec in comp_records:
        bucket = compliance_by_module.setdefault(rec.module, {"total": 0, "filed": 0, "pending_review": 0})
        bucket["total"] += 1
        if rec.status == "filed":
            bucket["filed"] += 1
        if rec.status == "pending_review":
            bucket["pending_review"] += 1

    # Employee workload (CEO & CA only)
    employee_workload = []
    if current_user.role_code in {"ceo_admin", "chartered_accountant"}:
        emps = db.query(Employee).filter(Employee.is_active.is_(True)).all()
        for emp in emps:
            emp_tasks = [t for t in tasks if t.assigned_to == emp.id]
            employee_workload.append(
                {
                    "employee_id": emp.id,
                    "employee_code": emp.employee_code,
                    "full_name": emp.profile.full_name,
                    "designation": emp.designation,
                    "open_tasks": sum(1 for t in emp_tasks if t.status != "completed"),
                    "completed_tasks": sum(1 for t in emp_tasks if t.status == "completed"),
                }
            )

    # Financial / invoice summary (CEO, CA, and client for own invoices)
    financial_summary = None
    if current_user.role_code in {"ceo_admin", "chartered_accountant", "individual_client", "business_client"}:
        invs = _scope(db.query(Invoice), Invoice.client_id).all()
        valid = [i for i in invs if i.payment_status != "cancelled"]
        billed = sum(float(i.total_amount) for i in valid)
        collected = sum(float(i.amount_paid) for i in valid)
        financial_summary = {
            "total_invoices": len(valid),
            "paid_invoices": sum(1 for i in valid if i.payment_status == "paid"),
            "total_billed": round(billed, 2),
            "total_collected": round(collected, 2),
            "total_outstanding": round(max(0.0, billed - collected), 2),
        }

    return {
        "client_summary": client_summary,
        "task_summary": task_summary,
        "document_summary": document_summary,
        "compliance_by_module": compliance_by_module,
        "employee_workload": employee_workload,
        "financial_summary": financial_summary,
    }
