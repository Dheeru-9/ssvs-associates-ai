"""Client requests, client-visible vs internal-only messages, and notifications endpoints."""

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
from ..models.client import Client
from ..models.communication import ClientRequest, Message, Notification
from ..models.user import Profile
from ..schemas.common import ClientRequestCreate, ClientRequestUpdate, MessageCreate
from ..services.audit_service import notify_user, record_activity

router = APIRouter(prefix="/api/communication", tags=["Communication & Notifications"])


@router.get("/requests")
def list_requests(
    client_id: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(ClientRequest)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(ClientRequest.client_id.in_(accessible))
    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(ClientRequest.client_id == client_id)

    rows = query.order_by(ClientRequest.updated_at.desc()).limit(200).all()
    return [
        {
            "id": r.id,
            "client_id": r.client_id,
            "request_type": r.request_type,
            "subject": r.subject,
            "description": r.description,
            "priority": r.priority,
            "status": r.status,
            "assigned_to": r.assigned_to,
            "created_by": r.created_by,
            "created_at": r.created_at.isoformat(),
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def create_request(
    payload: ClientRequestCreate,
    request: Request,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accessible = get_accessible_client_ids(db, current_user)
    target_client_id = payload.client_id
    if not target_client_id:
        if not is_internal_user(current_user) and accessible:
            target_client_id = accessible[0]
        else:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="client_id is required.")

    client = assert_client_access(db, current_user, target_client_id)

    req = ClientRequest(
        client_id=client.id,
        created_by=current_user.id,
        assigned_to=client.assigned_ca_id,
        request_type=payload.request_type,
        subject=payload.subject.strip(),
        description=payload.description.strip(),
        priority=payload.priority,
        status="open",
    )
    db.add(req)
    db.flush()

    if is_internal_user(current_user) and client.primary_profile_id:
        notify_user(
            db,
            recipient_id=client.primary_profile_id,
            title="New Firm Request / Action Needed",
            message=f"{req.subject}",
            category="request",
            link_path="communication",
        )
    elif not is_internal_user(current_user) and client.assigned_ca_id:
        from ..models.user import Employee

        ca_emp = db.query(Employee).filter(Employee.id == client.assigned_ca_id).first()
        if ca_emp:
            notify_user(
                db,
                recipient_id=ca_emp.profile_id,
                title=f"Client Request from {client.display_name}",
                message=req.subject,
                category="request",
                link_path="communication",
            )

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="request.created",
        entity_type="client_request",
        entity_id=req.id,
        client_id=client.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(req)
    return {
        "id": req.id,
        "client_id": req.client_id,
        "subject": req.subject,
        "status": req.status,
        "created_at": req.created_at.isoformat(),
    }


@router.patch("/requests/{request_id}")
def update_request(
    request_id: str,
    payload: ClientRequestUpdate,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    req = db.query(ClientRequest).filter(ClientRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found.")
    assert_client_access(db, current_user, req.client_id)
    req.status = payload.status
    if payload.assigned_to is not None:
        req.assigned_to = payload.assigned_to or None
    db.commit()
    return {"id": req.id, "status": req.status}


@router.get("/messages")
def list_messages(
    client_id: str,
    request_id: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return messages for an authorized client; internal notes are strictly hidden from clients."""
    assert_client_access(db, current_user, client_id)
    query = db.query(Message).filter(Message.client_id == client_id)
    if request_id:
        query = query.filter(Message.request_id == request_id)
    if not is_internal_user(current_user):
        query = query.filter(Message.is_internal_note.is_(False))

    rows = query.order_by(Message.created_at.asc()).limit(200).all()
    profiles = {p.id: p for p in db.query(Profile).all()}
    return [
        {
            "id": m.id,
            "client_id": m.client_id,
            "request_id": m.request_id,
            "sender_id": m.sender_id,
            "sender_name": profiles[m.sender_id].full_name if m.sender_id in profiles else "User",
            "sender_role": profiles[m.sender_id].role_code if m.sender_id in profiles else "unknown",
            "body": m.body,
            "is_internal_note": m.is_internal_note,
            "created_at": m.created_at.isoformat(),
        }
        for m in rows
    ]


@router.post("/messages", status_code=status.HTTP_201_CREATED)
def post_message(
    payload: MessageCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Post a client-visible message or internal firm note."""
    assert_client_access(db, current_user, payload.client_id)
    is_internal = payload.is_internal_note if is_internal_user(current_user) else False

    msg = Message(
        client_id=payload.client_id,
        request_id=payload.request_id or None,
        task_id=payload.task_id or None,
        sender_id=current_user.id,
        body=payload.body.strip(),
        is_internal_note=is_internal,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "client_id": msg.client_id,
        "body": msg.body,
        "is_internal_note": msg.is_internal_note,
        "created_at": msg.created_at.isoformat(),
    }


@router.get("/notifications")
def list_notifications(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Notification)
        .filter(Notification.recipient_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "link_path": n.link_path,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.recipient_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.recipient_id == current_user.id, Notification.is_read.is_(False)
    ).update({"is_read": True})
    db.commit()
    return {"status": "ok"}
