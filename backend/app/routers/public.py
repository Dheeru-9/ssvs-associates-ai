"""Public corporate website API: configurable firm profile, services, calendar & contact form."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_client_ip, require_roles
from ..models.compliance import ComplianceDeadline
from ..models.communication import Notification
from ..models.system import ContactInquiry, SystemSetting
from ..models.user import Profile
from ..schemas.common import ContactInquiryCreate
from ..services.audit_service import notify_user, record_activity

router = APIRouter(prefix="/api/public", tags=["Public Website"])


@router.get("/firm-info")
def get_public_firm_info(db: Session = Depends(get_db)):
    """Return public firm profile, confirmed/configurable service catalog, and statutory due dates."""
    settings_rows = db.query(SystemSetting).filter(SystemSetting.is_public.is_(True)).all()
    settings_map = {row.key: row.value_json for row in settings_rows}

    statutory_deadlines = (
        db.query(ComplianceDeadline)
        .filter(ComplianceDeadline.is_statutory_template.is_(True))
        .order_by(ComplianceDeadline.due_date.asc())
        .all()
    )

    return {
        "firm_profile": settings_map.get("firm_profile", {}),
        "services": settings_map.get("firm_services", []),
        "team": settings_map.get("firm_team", []),
        "statutory_deadlines": [
            {
                "id": d.id,
                "category": d.category,
                "title": d.title,
                "description": d.description,
                "period_label": d.period_label,
                "due_date": d.due_date.isoformat(),
            }
            for d in statutory_deadlines
        ],
    }


@router.post("/contact", status_code=status.HTTP_201_CREATED)
def submit_contact_inquiry(
    payload: ContactInquiryCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    """Validate and persist Contact Us inquiry with honeypot spam check."""
    if payload.website_hp and payload.website_hp.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Spam check failed.")

    inquiry = ContactInquiry(
        name=payload.name.strip(),
        email=payload.email.strip().lower(),
        phone=payload.phone.strip() if payload.phone else None,
        company=payload.company.strip() if payload.company else None,
        service_interest=payload.service_interest,
        message=payload.message.strip(),
        ip_address=get_client_ip(request),
    )
    db.add(inquiry)
    db.flush()

    admins = (
        db.query(Profile)
        .filter(Profile.role_code.in_(["ceo_admin", "chartered_accountant"]), Profile.is_active.is_(True))
        .all()
    )
    for admin in admins:
        notify_user(
            db,
            recipient_id=admin.id,
            title="New Website Contact Inquiry",
            message=f"{inquiry.name} ({inquiry.email}) inquired about {inquiry.service_interest or 'General Advisory'}.",
            category="inquiry",
            link_path="communication",
        )

    record_activity(
        db,
        actor_id=None,
        actor_role="public",
        action="public.contact_submitted",
        entity_type="contact_inquiry",
        entity_id=inquiry.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {
        "id": inquiry.id,
        "status": "received",
        "message": "Thank you for contacting SSVS Associates. Our team will respond shortly.",
    }


@router.get("/inquiries")
def list_contact_inquiries(
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """List contact inquiries for CEO and Chartered Accountants."""
    rows = db.query(ContactInquiry).order_by(ContactInquiry.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "email": r.email,
            "phone": r.phone,
            "company": r.company,
            "service_interest": r.service_interest,
            "message": r.message,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
