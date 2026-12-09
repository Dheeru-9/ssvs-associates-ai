"""Client management, business company profiles, contacts, and staff assignment endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import (
    assert_client_access,
    get_accessible_client_ids,
    get_client_ip,
    get_current_user,
    require_roles,
)
from ..models.client import Client, ClientAssignment, ClientContact, Company
from ..models.system import ActivityLog
from ..models.user import Employee, LocalCredential, Profile
from ..schemas.common import ClientAssignmentCreate, ClientContactCreate, ClientCreate, ClientUpdate
from ..services.audit_service import record_activity
from ..services.security import hash_password

router = APIRouter(prefix="/api/clients", tags=["Clients"])


def _serialize_client(c: Client, include_details: bool = False) -> dict:
    data = {
        "id": c.id,
        "client_code": c.client_code,
        "client_type": c.client_type,
        "display_name": c.display_name,
        "pan": c.pan,
        "aadhaar_masked": c.aadhaar_masked,
        "gstin": c.gstin,
        "tan": c.tan,
        "email": c.email,
        "phone": c.phone,
        "address": c.address,
        "city": c.city,
        "state": c.state,
        "pincode": c.pincode,
        "category": c.category,
        "onboarding_status": c.onboarding_status,
        "status": c.status,
        "assigned_ca_id": c.assigned_ca_id,
        "checklist_json": c.checklist_json,
        "notes": c.notes,
        "created_at": c.created_at.isoformat(),
        "company": (
            {
                "id": c.company.id,
                "legal_name": c.company.legal_name,
                "trade_name": c.company.trade_name,
                "cin": c.company.cin,
                "llpin": c.company.llpin,
                "entity_type": c.company.entity_type,
                "roc_jurisdiction": c.company.roc_jurisdiction,
                "gstin": c.company.gstin,
                "tan": c.company.tan,
                "pan": c.company.pan,
                "financial_year_end": c.company.financial_year_end,
            }
            if c.company
            else None
        ),
    }
    if include_details:
        data["contacts"] = [
            {
                "id": ct.id,
                "full_name": ct.full_name,
                "designation": ct.designation,
                "email": ct.email,
                "phone": ct.phone,
                "din": ct.din,
                "is_primary": ct.is_primary,
                "is_authorized_signatory": ct.is_authorized_signatory,
            }
            for ct in c.contacts
        ]
        data["assignments"] = [
            {
                "id": a.id,
                "employee_id": a.employee_id,
                "assignment_role": a.assignment_role,
                "is_active": a.is_active,
                "assigned_at": a.assigned_at.isoformat(),
            }
            for a in c.assignments
            if a.is_active
        ]
    return data


@router.get("")
def list_clients(
    q: str | None = None,
    client_type: str | None = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List clients strictly scoped to the authenticated user's access level."""
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(Client)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(Client.id.in_(accessible))
    if client_type in {"individual", "business"}:
        query = query.filter(Client.client_type == client_type)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Client.display_name.ilike(like))
            | (Client.client_code.ilike(like))
            | (Client.pan.ilike(like))
            | (Client.gstin.ilike(like))
        )

    rows = query.order_by(Client.display_name.asc()).all()
    return [_serialize_client(c, include_details=True) for c in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_client(
    payload: ClientCreate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """Create an individual or business client record, optional portal user, and default checklist."""
    code = payload.client_code.strip().upper()
    if db.query(Client).filter(Client.client_code == code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Client code already exists.")

    primary_profile_id = None
    if payload.create_portal_user:
        if not payload.email or not payload.portal_password:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Email and portal_password are required to create a client login.",
            )
        email = payload.email.strip().lower()
        if db.query(Profile).filter(Profile.email == email).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Client portal email already exists.")
        role_code = "business_client" if payload.client_type == "business" else "individual_client"
        client_profile = Profile(
            email=email,
            full_name=payload.display_name.strip(),
            phone=payload.phone,
            role_code=role_code,
            is_active=True,
        )
        db.add(client_profile)
        db.flush()
        db.add(LocalCredential(profile_id=client_profile.id, password_hash=hash_password(payload.portal_password)))
        primary_profile_id = client_profile.id

    default_checklist = (
        [
            {"item": "PAN & Aadhaar KYC", "completed": bool(payload.pan)},
            {"item": "Bank Statements", "completed": False},
            {"item": "Form 16 / AIS / 26AS", "completed": False},
        ]
        if payload.client_type == "individual"
        else [
            {"item": "Certificate of Incorporation / Deed", "completed": False},
            {"item": "PAN & TAN Copy", "completed": bool(payload.pan)},
            {"item": "GST Certificate", "completed": bool(payload.gstin)},
            {"item": "Bank Statements", "completed": False},
        ]
    )

    client = Client(
        client_code=code,
        client_type=payload.client_type,
        display_name=payload.display_name.strip(),
        primary_profile_id=primary_profile_id,
        pan=payload.pan.upper() if payload.pan else None,
        aadhaar_masked=payload.aadhaar_masked,
        gstin=payload.gstin.upper() if payload.gstin else None,
        tan=payload.tan.upper() if payload.tan else None,
        email=payload.email.strip().lower() if payload.email else None,
        phone=payload.phone,
        address=payload.address,
        city=payload.city,
        state=payload.state,
        pincode=payload.pincode,
        category=payload.category,
        onboarding_status=payload.onboarding_status,
        assigned_ca_id=payload.assigned_ca_id or None,
        checklist_json=default_checklist,
        notes=payload.notes,
    )
    db.add(client)
    db.flush()

    if payload.client_type == "business":
        db.add(
            Company(
                client_id=client.id,
                legal_name=payload.legal_name or payload.display_name.strip(),
                cin=payload.cin.upper() if payload.cin else None,
                entity_type=payload.entity_type or "Private Limited",
                roc_jurisdiction=payload.roc_jurisdiction,
                gstin=client.gstin,
                tan=client.tan,
                pan=client.pan,
                registered_address=client.address,
            )
        )

    if payload.assigned_ca_id:
        db.add(
            ClientAssignment(
                client_id=client.id,
                employee_id=payload.assigned_ca_id,
                assignment_role="lead_ca",
                assigned_by=current_user.id,
            )
        )

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="client.created",
        entity_type="client",
        entity_id=client.id,
        client_id=client.id,
        details={"client_code": client.client_code, "client_type": client.client_type},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(client)
    return _serialize_client(client, include_details=True)


@router.get("/{client_id}")
def get_client_detail(
    client_id: str,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return authorized client profile, contacts, assignments, and activity history."""
    client = assert_client_access(db, current_user, client_id)
    data = _serialize_client(client, include_details=True)
    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.client_id == client.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(20)
        .all()
    )
    data["activity_history"] = [
        {"action": l.action, "actor_role": l.actor_role, "details": l.details_json, "created_at": l.created_at.isoformat()}
        for l in logs
    ]
    return data


@router.patch("/{client_id}")
def update_client(
    client_id: str,
    payload: ClientUpdate,
    request: Request,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update client profile; clients can update only their permitted contact/address fields."""
    client = assert_client_access(db, current_user, client_id)
    is_manager = current_user.role_code in {"ceo_admin", "chartered_accountant"}

    if not is_manager:
        # Clients may only update contact info
        if current_user.role_code not in {"individual_client", "business_client"}:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions to edit client.")
        for field in ("phone", "address", "city", "state", "pincode"):
            val = getattr(payload, field)
            if val is not None:
                setattr(client, field, val)
    else:
        for field in (
            "display_name",
            "email",
            "phone",
            "pan",
            "gstin",
            "tan",
            "address",
            "city",
            "state",
            "pincode",
            "category",
            "onboarding_status",
            "status",
            "assigned_ca_id",
            "checklist_json",
            "notes",
        ):
            val = getattr(payload, field)
            if val is not None:
                setattr(client, field, val)

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="client.updated",
        entity_type="client",
        entity_id=client.id,
        client_id=client.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(client)
    return _serialize_client(client, include_details=True)


@router.post("/{client_id}/assignments", status_code=status.HTTP_201_CREATED)
def assign_staff_to_client(
    client_id: str,
    payload: ClientAssignmentCreate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """Assign a CA, employee, or article assistant to a client."""
    client = assert_client_access(db, current_user, client_id)
    emp = db.query(Employee).filter(Employee.id == payload.employee_id, Employee.is_active.is_(True)).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active employee not found.")

    existing = (
        db.query(ClientAssignment)
        .filter(ClientAssignment.client_id == client.id, ClientAssignment.employee_id == emp.id)
        .first()
    )
    if existing:
        existing.assignment_role = payload.assignment_role
        existing.is_active = True
        existing.assigned_by = current_user.id
        assignment = existing
    else:
        assignment = ClientAssignment(
            client_id=client.id,
            employee_id=emp.id,
            assignment_role=payload.assignment_role,
            assigned_by=current_user.id,
            is_active=True,
        )
        db.add(assignment)

    if payload.assignment_role == "lead_ca":
        client.assigned_ca_id = emp.id

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="client.staff_assigned",
        entity_type="client_assignment",
        entity_id=emp.id,
        client_id=client.id,
        details={"employee_code": emp.employee_code, "assignment_role": payload.assignment_role},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"id": assignment.id, "client_id": client.id, "employee_id": emp.id, "assignment_role": assignment.assignment_role}


@router.post("/{client_id}/contacts", status_code=status.HTTP_201_CREATED)
def add_client_contact(
    client_id: str,
    payload: ClientContactCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add an authorized contact or director to a client."""
    client = assert_client_access(db, current_user, client_id)
    if current_user.role_code == "article_assistant":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")

    contact = ClientContact(
        client_id=client.id,
        full_name=payload.full_name.strip(),
        designation=payload.designation,
        email=payload.email.lower() if payload.email else None,
        phone=payload.phone,
        din=payload.din,
        is_primary=payload.is_primary,
        is_authorized_signatory=payload.is_authorized_signatory,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return {
        "id": contact.id,
        "full_name": contact.full_name,
        "designation": contact.designation,
        "email": contact.email,
        "phone": contact.phone,
        "din": contact.din,
        "is_primary": contact.is_primary,
        "is_authorized_signatory": contact.is_authorized_signatory,
    }
