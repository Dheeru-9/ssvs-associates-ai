"""Task management, assignment, review workflow, and comments endpoints."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import (
    INTERNAL_ROLES,
    assert_client_access,
    get_accessible_client_ids,
    get_client_ip,
    get_current_user,
    get_employee_for_user,
    is_internal_user,
    require_roles,
)
from ..models.task import Task, TaskComment
from ..models.user import Employee, Profile
from ..schemas.common import TaskCommentCreate, TaskCreate, TaskUpdate
from ..services.audit_service import notify_user, record_activity

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


def _serialize_task(t: Task) -> dict:
    return {
        "id": t.id,
        "client_id": t.client_id,
        "title": t.title,
        "description": t.description,
        "task_type": t.task_type,
        "priority": t.priority,
        "status": t.status,
        "assigned_to": t.assigned_to,
        "created_by": t.created_by,
        "reviewed_by": t.reviewed_by,
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "review_notes": t.review_notes,
        "attachment_document_id": t.attachment_document_id,
        "created_at": t.created_at.isoformat(),
        "updated_at": t.updated_at.isoformat(),
        "comments": [
            {
                "id": c.id,
                "author_id": c.author_id,
                "comment": c.comment,
                "is_internal": c.is_internal,
                "created_at": c.created_at.isoformat(),
            }
            for c in (t.comments or [])
        ],
    }


@router.get("")
def list_tasks(
    client_id: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List tasks scoped to user role and client/employee assignments."""
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(Task)

    if current_user.role_code in {"ca_employee", "article_assistant"}:
        emp = get_employee_for_user(db, current_user)
        if emp:
            query = query.filter(
                (Task.assigned_to == emp.id) | (Task.client_id.in_(accessible or ["__NONE__"]))
            )
        else:
            return []
    elif accessible is not None:
        if not accessible:
            return []
        query = query.filter(Task.client_id.in_(accessible))

    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(Task.client_id == client_id)
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority:
        query = query.filter(Task.priority == priority)

    tasks = query.order_by(Task.created_at.desc()).limit(200).all()
    res = []
    for t in tasks:
        item = _serialize_task(t)
        if not is_internal_user(current_user):
            item["comments"] = [c for c in item["comments"] if not c["is_internal"]]
        res.append(item)
    return res


@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant", "ca_employee")),
    db: Session = Depends(get_db),
):
    """Create and optionally assign a practice task."""
    if payload.client_id:
        assert_client_access(db, current_user, payload.client_id)

    task = Task(
        client_id=payload.client_id or None,
        title=payload.title.strip(),
        description=payload.description,
        task_type=payload.task_type,
        priority=payload.priority,
        status=payload.status,
        assigned_to=payload.assigned_to or None,
        created_by=current_user.id,
        due_date=payload.due_date,
        attachment_document_id=payload.attachment_document_id or None,
    )
    db.add(task)
    db.flush()

    if payload.assigned_to:
        emp = db.query(Employee).filter(Employee.id == payload.assigned_to).first()
        if emp:
            notify_user(
                db,
                recipient_id=emp.profile_id,
                title="New Task Assigned",
                message=f"You were assigned task: {task.title}",
                category="task",
                link_path="tasks",
            )

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="task.created",
        entity_type="task",
        entity_id=task.id,
        client_id=task.client_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(task)
    return _serialize_task(task)


@router.patch("/{task_id}")
def update_task(
    task_id: str,
    payload: TaskUpdate,
    request: Request,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    """Update task progress; submitting to completed requires CA or CEO approval."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
    if task.client_id:
        assert_client_access(db, current_user, task.client_id)

    if payload.status == "completed" and current_user.role_code not in {"ceo_admin", "chartered_accountant"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a Chartered Accountant or CEO can mark a reviewed task as Completed. Submit as 'pending_review' first.",
        )

    for field in ("title", "description", "task_type", "priority", "assigned_to", "due_date", "review_notes", "attachment_document_id"):
        val = getattr(payload, field)
        if val is not None:
            setattr(task, field, val)

    if payload.status is not None:
        task.status = payload.status
        if payload.status == "completed":
            task.reviewed_by = current_user.id
            task.completed_at = datetime.now(timezone.utc)

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="task.updated",
        entity_type="task",
        entity_id=task.id,
        client_id=task.client_id,
        details={"status": task.status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(task)
    return _serialize_task(task)


@router.post("/{task_id}/comments", status_code=status.HTTP_201_CREATED)
def add_task_comment(
    task_id: str,
    payload: TaskCommentCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a comment to an authorized task."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
    if task.client_id:
        assert_client_access(db, current_user, task.client_id)
    elif not is_internal_user(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    is_internal = payload.is_internal if is_internal_user(current_user) else False
    comment = TaskComment(
        task_id=task.id,
        author_id=current_user.id,
        comment=payload.comment.strip(),
        is_internal=is_internal,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {
        "id": comment.id,
        "task_id": comment.task_id,
        "author_id": comment.author_id,
        "comment": comment.comment,
        "is_internal": comment.is_internal,
        "created_at": comment.created_at.isoformat(),
    }
