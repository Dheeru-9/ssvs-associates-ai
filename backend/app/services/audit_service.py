"""Audit activity logging and user notification helpers."""

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from ..models.communication import Notification
from ..models.system import ActivityLog


def record_activity(
    db: Session,
    *,
    actor_id: Optional[str],
    actor_role: Optional[str],
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    client_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> ActivityLog:
    """Persist an immutable audit log entry."""
    entry = ActivityLog(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        client_id=client_id,
        details_json=details or {},
        ip_address=ip_address,
    )
    db.add(entry)
    return entry


def notify_user(
    db: Session,
    *,
    recipient_id: str,
    title: str,
    message: str,
    category: str = "general",
    link_path: Optional[str] = None,
) -> Notification:
    """Create a notification record for a user."""
    notif = Notification(
        recipient_id=recipient_id,
        title=title,
        message=message,
        category=category,
        link_path=link_path,
    )
    db.add(notif)
    return notif
