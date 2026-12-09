"""CEO / Super Administrator settings, roles, and audit log endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_client_ip, require_roles
from ..models.system import ActivityLog, SystemSetting
from ..models.user import Profile, Role
from ..schemas.common import SettingUpdateRequest
from ..services.audit_service import record_activity

router = APIRouter(prefix="/api/admin", tags=["Administration"])


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = 100,
    _: Profile = Depends(require_roles("ceo_admin")),
    db: Session = Depends(get_db),
):
    """Return firm-wide security and operational audit logs (CEO only)."""
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(min(limit, 500)).all()
    profiles = {p.id: p.email for p in db.query(Profile).all()}
    return [
        {
            "id": l.id,
            "actor_id": l.actor_id,
            "actor_email": profiles.get(l.actor_id) if l.actor_id else "public/system",
            "actor_role": l.actor_role,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "client_id": l.client_id,
            "details": l.details_json,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/roles")
def list_roles(
    _: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    roles = db.query(Role).order_by(Role.code.asc()).all()
    return [
        {"code": r.code, "name": r.name, "description": r.description, "is_internal": r.is_internal}
        for r in roles
    ]


@router.get("/settings")
def list_settings(
    _: Profile = Depends(require_roles("ceo_admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.key.asc()).all()
    return [
        {
            "key": r.key,
            "value_json": r.value_json,
            "description": r.description,
            "is_public": r.is_public,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.put("/settings/{key}")
def upsert_setting(
    key: str,
    payload: SettingUpdateRequest,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin")),
    db: Session = Depends(get_db),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not row:
        row = SystemSetting(
            key=key,
            value_json=payload.value_json,
            description=payload.description,
            is_public=bool(payload.is_public),
            updated_by=current_user.id,
        )
        db.add(row)
    else:
        row.value_json = payload.value_json
        if payload.description is not None:
            row.description = payload.description
        if payload.is_public is not None:
            row.is_public = payload.is_public
        row.updated_by = current_user.id

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="settings.updated",
        entity_type="system_setting",
        entity_id=key,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"key": row.key, "value_json": row.value_json, "is_public": row.is_public}
