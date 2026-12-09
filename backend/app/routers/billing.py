"""Billing, Tax Invoices (GST CGST/SGST/IGST), Payments & Server-side PDF Generation."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import (
    assert_client_access,
    get_accessible_client_ids,
    get_client_ip,
    require_roles,
)
from ..models.billing import Invoice, InvoiceItem, Payment
from ..models.client import Client
from ..models.system import SystemSetting
from ..models.user import Profile
from ..schemas.common import InvoiceCreate, PaymentCreate
from ..services.audit_service import record_activity
from ..services.pdf_invoice import generate_invoice_pdf

router = APIRouter(prefix="/api/billing", tags=["Billing & Invoices"])


def _serialize_invoice(inv: Invoice, client: Optional[Client] = None) -> dict:
    return {
        "id": inv.id,
        "invoice_number": inv.invoice_number,
        "client_id": inv.client_id,
        "client_name": client.display_name if client else None,
        "client_gstin": client.gstin if client else None,
        "issue_date": inv.issue_date.isoformat(),
        "due_date": inv.due_date.isoformat(),
        "subtotal": float(inv.subtotal),
        "cgst_rate": float(inv.cgst_rate),
        "sgst_rate": float(inv.sgst_rate),
        "igst_rate": float(inv.igst_rate),
        "cgst_amount": float(inv.cgst_amount),
        "sgst_amount": float(inv.sgst_amount),
        "igst_amount": float(inv.igst_amount),
        "total_amount": float(inv.total_amount),
        "amount_paid": float(inv.amount_paid),
        "balance_due": round(max(0.0, float(inv.total_amount) - float(inv.amount_paid)), 2),
        "payment_status": inv.payment_status,
        "notes": inv.notes,
        "created_at": inv.created_at.isoformat(),
        "items": [
            {
                "id": it.id,
                "description": it.description,
                "sac_code": it.sac_code,
                "quantity": float(it.quantity),
                "unit_price": float(it.unit_price),
                "amount": float(it.amount),
            }
            for it in (inv.items or [])
        ],
        "payments": [
            {
                "id": p.id,
                "payment_date": p.payment_date.isoformat(),
                "amount": float(p.amount),
                "payment_mode": p.payment_mode,
                "reference_number": p.reference_number,
            }
            for p in (inv.payments or [])
        ],
    }


@router.get("/invoices")
def list_invoices(
    client_id: Optional[str] = None,
    current_user: Profile = Depends(
        require_roles("ceo_admin", "chartered_accountant", "individual_client", "business_client")
    ),
    db: Session = Depends(get_db),
):
    """List authorized invoices."""
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(Invoice)
    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(Invoice.client_id.in_(accessible))
    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(Invoice.client_id == client_id)

    invs = query.order_by(Invoice.created_at.desc()).limit(200).all()
    clients = {c.id: c for c in db.query(Client).all()}
    return [_serialize_invoice(inv, clients.get(inv.client_id)) for inv in invs]


@router.post("/invoices", status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """Create a GST-compliant CA tax invoice with server-computed totals."""
    client = assert_client_access(db, current_user, payload.client_id)

    subtotal = 0.0
    computed_items = []
    for idx, item in enumerate(payload.items):
        line_amount = round(float(item.quantity) * float(item.unit_price), 2)
        subtotal += line_amount
        computed_items.append((idx, item, line_amount))

    subtotal = round(subtotal, 2)
    cgst_amt = round(subtotal * (payload.cgst_rate / 100.0), 2)
    sgst_amt = round(subtotal * (payload.sgst_rate / 100.0), 2)
    igst_amt = round(subtotal * (payload.igst_rate / 100.0), 2)
    total = round(subtotal + cgst_amt + sgst_amt + igst_amt, 2)

    year = payload.issue_date.year
    seq = db.query(Invoice).count() + 1
    inv_number = f"SSVS/{year}/{seq:04d}"
    while db.query(Invoice).filter(Invoice.invoice_number == inv_number).first():
        seq += 1
        inv_number = f"SSVS/{year}/{seq:04d}"

    inv = Invoice(
        invoice_number=inv_number,
        client_id=client.id,
        issue_date=payload.issue_date,
        due_date=payload.due_date,
        subtotal=subtotal,
        cgst_rate=payload.cgst_rate,
        sgst_rate=payload.sgst_rate,
        igst_rate=payload.igst_rate,
        cgst_amount=cgst_amt,
        sgst_amount=sgst_amt,
        igst_amount=igst_amt,
        total_amount=total,
        amount_paid=0.0,
        payment_status="issued",
        notes=payload.notes,
        created_by=current_user.id,
    )
    db.add(inv)
    db.flush()

    for idx, item, line_amount in computed_items:
        db.add(
            InvoiceItem(
                invoice_id=inv.id,
                description=item.description.strip(),
                sac_code=item.sac_code,
                quantity=item.quantity,
                unit_price=item.unit_price,
                amount=line_amount,
                sort_order=idx,
            )
        )

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="invoice.created",
        entity_type="invoice",
        entity_id=inv.id,
        client_id=client.id,
        details={"invoice_number": inv.invoice_number, "total": total},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(inv)
    return _serialize_invoice(inv, client)


@router.get("/invoices/{invoice_id}/pdf")
def download_invoice_pdf(
    invoice_id: str,
    current_user: Profile = Depends(
        require_roles("ceo_admin", "chartered_accountant", "individual_client", "business_client")
    ),
    db: Session = Depends(get_db),
):
    """Render and stream an authentic PDF tax invoice."""
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")
    client = assert_client_access(db, current_user, inv.client_id)

    firm_setting = db.query(SystemSetting).filter(SystemSetting.key == "firm_profile").first()
    firm = firm_setting.value_json if firm_setting and isinstance(firm_setting.value_json, dict) else {}

    pdf_bytes = generate_invoice_pdf(
        firm_name=firm.get("firm_name", "SSVS Associates"),
        firm_address=firm.get("head_office", "Hyderabad, India"),
        firm_gstin=firm.get("gstin", "36AABFS0000A1Z5"),
        firm_email=firm.get("email", "contact@ssvsassociates.example.com"),
        invoice_number=inv.invoice_number,
        issue_date=inv.issue_date.isoformat(),
        due_date=inv.due_date.isoformat(),
        payment_status=inv.payment_status,
        client_name=client.display_name,
        client_gstin=client.gstin,
        client_address=client.address,
        items=[
            {
                "description": it.description,
                "sac_code": it.sac_code,
                "quantity": float(it.quantity),
                "unit_price": float(it.unit_price),
                "amount": float(it.amount),
            }
            for it in inv.items
        ],
        subtotal=float(inv.subtotal),
        cgst_rate=float(inv.cgst_rate),
        sgst_rate=float(inv.sgst_rate),
        igst_rate=float(inv.igst_rate),
        cgst_amount=float(inv.cgst_amount),
        sgst_amount=float(inv.sgst_amount),
        igst_amount=float(inv.igst_amount),
        total_amount=float(inv.total_amount),
        amount_paid=float(inv.amount_paid),
        notes=inv.notes,
    )
    safe_inv = inv.invoice_number.replace("/", "_")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_inv}.pdf"'},
    )


@router.post("/invoices/{invoice_id}/payments", status_code=status.HTTP_201_CREATED)
def record_payment(
    invoice_id: str,
    payload: PaymentCreate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """Record a payment against an invoice and update balance/status."""
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")
    assert_client_access(db, current_user, inv.client_id)

    payment = Payment(
        invoice_id=inv.id,
        client_id=inv.client_id,
        payment_date=payload.payment_date,
        amount=payload.amount,
        payment_mode=payload.payment_mode,
        reference_number=payload.reference_number,
        notes=payload.notes,
        recorded_by=current_user.id,
    )
    db.add(payment)

    new_paid = round(float(inv.amount_paid) + float(payload.amount), 2)
    inv.amount_paid = new_paid
    inv.payment_status = "paid" if new_paid >= float(inv.total_amount) else "partially_paid"

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="invoice.payment_recorded",
        entity_type="invoice",
        entity_id=inv.id,
        client_id=inv.client_id,
        details={"amount": payload.amount, "status": inv.payment_status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(inv)
    return _serialize_invoice(inv)
