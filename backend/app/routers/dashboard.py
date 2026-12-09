"""Role-specific practice management dashboard overview backed by live database queries."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import (
    get_accessible_client_ids,
    get_current_user,
    get_employee_for_user,
    is_internal_user,
)
from ..models.billing import Invoice
from ..models.client import Client
from ..models.communication import ClientRequest
from ..models.compliance import ComplianceDeadline, ComplianceRecord, DSCToken
from ..models.document import Document
from ..models.system import ActivityLog
from ..models.task import Task
from ..models.user import Employee, Profile

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/overview")
def get_dashboard_overview(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return real database metrics and feeds strictly scoped to the user's role."""
    accessible_ids = get_accessible_client_ids(db, current_user)
    today = date.today()
    next_30_days = today + timedelta(days=30)

    def _scope_client(q, col):
        if accessible_ids is None:
            return q
        if not accessible_ids:
            return q.filter(col == "__NONE__")
        return q.filter(col.in_(accessible_ids))

    # Clients count
    client_q = _scope_client(db.query(Client).filter(Client.status != "archived"), Client.id)
    total_clients = client_q.count()

    # Employees count (only meaningful for internal staff)
    total_employees = (
        db.query(Employee).filter(Employee.is_active.is_(True)).count()
        if current_user.role_code in {"ceo_admin", "chartered_accountant"}
        else 0
    )

    # Tasks metrics
    task_q = db.query(Task)
    if current_user.role_code in {"ca_employee", "article_assistant"}:
        emp = get_employee_for_user(db, current_user)
        if emp:
            task_q = task_q.filter((Task.assigned_to == emp.id) | (Task.client_id.in_(accessible_ids or ["__NONE__"])))
    elif accessible_ids is not None:
        task_q = _scope_client(task_q, Task.client_id)

    all_tasks = task_q.all()
    pending_tasks = sum(1 for t in all_tasks if t.status in {"not_started", "in_progress", "pending_review", "on_hold"})
    completed_tasks = sum(1 for t in all_tasks if t.status == "completed")
    overdue_tasks = sum(
        1
        for t in all_tasks
        if t.status != "completed" and (t.status == "overdue" or (t.due_date is not None and t.due_date < today))
    )

    # Documents awaiting review
    doc_q = _scope_client(db.query(Document).filter(Document.is_deleted.is_(False)), Document.client_id)
    if not is_internal_user(current_user):
        doc_q = doc_q.filter(Document.is_client_visible.is_(True))
    docs_awaiting_review = doc_q.filter(Document.status.in_(["uploaded", "pending_review"])).count()
    total_documents = doc_q.count()

    # Upcoming compliance deadlines
    deadline_q = db.query(ComplianceDeadline).filter(
        ComplianceDeadline.due_date >= today,
        ComplianceDeadline.due_date <= next_30_days,
        ComplianceDeadline.filing_status != "filed",
    )
    if accessible_ids is not None:
        deadline_q = deadline_q.filter(
            (ComplianceDeadline.is_statutory_template.is_(True))
            | (ComplianceDeadline.client_id.in_(accessible_ids or ["__NONE__"]))
        )
    upcoming_deadlines = [
        {
            "id": d.id,
            "title": d.title,
            "category": d.category,
            "period_label": d.period_label,
            "due_date": d.due_date.isoformat(),
            "filing_status": d.filing_status,
        }
        for d in deadline_q.order_by(ComplianceDeadline.due_date.asc()).limit(8).all()
    ]

    # Pending client requests
    req_q = _scope_client(
        db.query(ClientRequest).filter(ClientRequest.status.in_(["open", "in_progress", "waiting_on_client"])),
        ClientRequest.client_id,
    )
    pending_requests = req_q.count()

    # Revenue / Invoice summary (authorized roles only)
    revenue_summary = None
    if current_user.role_code in {"ceo_admin", "chartered_accountant", "individual_client", "business_client"}:
        inv_q = _scope_client(db.query(Invoice), Invoice.client_id)
        invs = inv_q.all()
        total_billed = sum(float(i.total_amount) for i in invs if i.payment_status != "cancelled")
        total_collected = sum(float(i.amount_paid) for i in invs if i.payment_status != "cancelled")
        revenue_summary = {
            "invoice_count": len(invs),
            "total_billed": round(total_billed, 2),
            "total_collected": round(total_collected, 2),
            "outstanding": round(max(0.0, total_billed - total_collected), 2),
        }

    # Compliance records summary
    comp_q = _scope_client(db.query(ComplianceRecord), ComplianceRecord.client_id)
    comp_rows = comp_q.all()
    compliance_summary = {
        "total": len(comp_rows),
        "pending_review": sum(1 for c in comp_rows if c.status == "pending_review"),
        "filed": sum(1 for c in comp_rows if c.status == "filed"),
    }

    # Expiring DSC tokens (internal or own client)
    dsc_q = db.query(DSCToken)
    if accessible_ids is not None:
        dsc_q = dsc_q.filter(DSCToken.client_id.in_(accessible_ids or ["__NONE__"]))
    expiring_dsc = dsc_q.filter(DSCToken.expiry_date <= next_30_days).count()

    # Recent activity feed
    act_q = db.query(ActivityLog)
    if current_user.role_code != "ceo_admin":
        if accessible_ids is not None:
            act_q = act_q.filter(
                (ActivityLog.client_id.in_(accessible_ids or ["__NONE__"]))
                | (ActivityLog.actor_id == current_user.id)
            )
    recent_activity = [
        {
            "id": a.id,
            "action": a.action,
            "entity_type": a.entity_type,
            "actor_role": a.actor_role,
            "created_at": a.created_at.isoformat(),
            "details": a.details_json,
        }
        for a in act_q.order_by(ActivityLog.created_at.desc()).limit(10).all()
    ]

    return {
        "role_code": current_user.role_code,
        "metrics": {
            "total_clients": total_clients,
            "total_employees": total_employees,
            "pending_tasks": pending_tasks,
            "completed_tasks": completed_tasks,
            "overdue_tasks": overdue_tasks,
            "docs_awaiting_review": docs_awaiting_review,
            "total_documents": total_documents,
            "pending_requests": pending_requests,
            "expiring_dsc_tokens": expiring_dsc,
        },
        "revenue_summary": revenue_summary,
        "compliance_summary": compliance_summary,
        "upcoming_deadlines": upcoming_deadlines,
        "recent_activity": recent_activity,
    }
