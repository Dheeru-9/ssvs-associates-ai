"""Authentication, client registration, and profile management endpoints."""

from datetime import datetime, timezone
import re

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..dependencies import get_accessible_client_ids, get_client_ip, get_current_user, get_employee_for_user
from ..models.client import Client, Company
from ..models.communication import Notification
from ..models.user import LocalCredential, Profile
from ..schemas.common import LoginRequest, ProfileUpdateRequest, RegisterRequest
from ..services.audit_service import record_activity
from ..services.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user_context(db: Session, user: Profile) -> dict:
    emp = get_employee_for_user(db, user)
    client_ids = get_accessible_client_ids(db, user)
    unread_count = (
        db.query(Notification)
        .filter(Notification.recipient_id == user.id, Notification.is_read.is_(False))
        .count()
    )
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role_code": user.role_code,
        "is_active": user.is_active,
        "employee_id": emp.id if emp else None,
        "employee_code": emp.employee_code if emp else None,
        "designation": emp.designation if emp else None,
        "accessible_client_ids": client_ids,
        "unread_notifications": unread_count,
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate a firm staff member or client and issue a signed JWT."""
    email = payload.email.strip().lower()
    profile = db.query(Profile).filter(Profile.email == email).first()
    if not profile or not profile.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    cred = db.query(LocalCredential).filter(LocalCredential.profile_id == profile.id).first()
    authenticated = bool(cred and verify_password(payload.password, cred.password_hash))

    # Optional Supabase Auth verification when configured
    settings = get_settings()
    if not authenticated and settings.supabase_enabled and settings.supabase_anon_key:
        try:
            from supabase import create_client

            sb = create_client(settings.supabase_url, settings.supabase_anon_key)
            auth_res = sb.auth.sign_in_with_password({"email": email, "password": payload.password})
            if auth_res and auth_res.user:
                authenticated = True
        except Exception:
            authenticated = False

    if not authenticated:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    profile.last_login_at = datetime.now(timezone.utc)
    record_activity(
        db,
        actor_id=profile.id,
        actor_role=profile.role_code,
        action="user.login",
        entity_type="profile",
        entity_id=profile.id,
        ip_address=get_client_ip(request),
    )
    db.commit()

    token = create_access_token(subject=profile.id, role_code=profile.role_code, email=profile.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user_context(db, profile),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_client(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    """Public self-registration strictly limited to individual_client or business_client accounts."""
    email = payload.email.strip().lower()
    if db.query(Profile).filter(Profile.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    client_type = "business" if payload.account_type == "business_client" else "individual"
    profile = Profile(
        email=email,
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        role_code=payload.account_type,
        is_active=True,
    )
    db.add(profile)
    db.flush()

    db.add(LocalCredential(profile_id=profile.id, password_hash=hash_password(payload.password)))

    slug = re.sub(r"[^A-Z0-9]", "", profile.full_name.upper())[:4] or "CLNT"
    count = db.query(Client).count() + 1
    display = payload.company_name.strip() if (client_type == "business" and payload.company_name) else profile.full_name
    client = Client(
        client_code=f"SSVS-{slug}-{count:04d}",
        client_type=client_type,
        display_name=display,
        primary_profile_id=profile.id,
        email=email,
        phone=payload.phone,
        pan=payload.pan.upper() if payload.pan else None,
        gstin=payload.gstin.upper() if payload.gstin else None,
        category="Corporate" if client_type == "business" else "Individual",
        onboarding_status="in_progress",
        status="active",
        checklist_json=[
            {"item": "PAN Card", "completed": bool(payload.pan)},
            {"item": "Bank Statements", "completed": False},
            {"item": "Engagement Letter", "completed": False},
        ],
    )
    db.add(client)
    db.flush()

    if client_type == "business":
        db.add(
            Company(
                client_id=client.id,
                legal_name=display,
                gstin=client.gstin,
                pan=client.pan,
            )
        )

    record_activity(
        db,
        actor_id=profile.id,
        actor_role=profile.role_code,
        action="client.self_registered",
        entity_type="client",
        entity_id=client.id,
        client_id=client.id,
        ip_address=get_client_ip(request),
    )
    db.commit()

    token = create_access_token(subject=profile.id, role_code=profile.role_code, email=profile.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user_context(db, profile),
    }


@router.get("/me")
def get_me(current_user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return current authenticated user profile and access context."""
    return _serialize_user_context(db, current_user)


@router.patch("/profile")
def update_own_profile(
    payload: ProfileUpdateRequest,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow user to update permitted profile fields (never role or permissions)."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip() or None
    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="profile.updated",
        entity_type="profile",
        entity_id=current_user.id,
    )
    db.commit()
    db.refresh(current_user)
    return _serialize_user_context(db, current_user)


@router.get("/demo-accounts")
def get_demo_accounts(db: Session = Depends(get_db)):
    """Return demo evaluation hints only when DEMO_MODE is explicitly enabled in non-production."""
    settings = get_settings()
    if not settings.demo_mode or settings.app_env.lower() == "production":
        return {"enabled": False, "accounts": []}

    profiles = db.query(Profile).filter(Profile.is_active.is_(True)).order_by(Profile.role_code).all()
    seen_roles = set()
    accounts = []
    for p in profiles:
        if p.role_code not in seen_roles and p.email.endswith("@ssvs-demo.com"):
            seen_roles.add(p.role_code)
            accounts.append(
                {
                    "role_code": p.role_code,
                    "full_name": p.full_name,
                    "email": p.email,
                }
            )
    return {"enabled": True, "accounts": accounts}
