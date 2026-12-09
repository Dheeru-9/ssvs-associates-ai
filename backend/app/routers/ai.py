"""Local AI & Document Automation endpoints (no external paid APIs, strict human-review safeguards)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import (
    INTERNAL_ROLES,
    assert_client_access,
    get_accessible_client_ids,
    get_current_user,
    is_internal_user,
    require_roles,
)
from ..models.document import Document, DocumentCategory
from ..models.user import Profile
from ..schemas.common import ChatQueryRequest
from ..services.ai_document import (
    AI_REVIEW_DISCLAIMER,
    analyze_document_bytes,
    answer_tax_helpdesk_query,
)
from ..services.storage_service import get_storage_service

router = APIRouter(prefix="/api/ai", tags=["AI Document Assistance"])


@router.post("/analyze-document/{document_id}")
def analyze_document(
    document_id: str,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run local PDF/OCR extraction, classification, and identifier suggestions on an authorized document."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)
    if not is_internal_user(current_user) and not doc.is_client_visible:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    storage = get_storage_service()
    raw_bytes = storage.download_bytes(doc.storage_bucket, doc.storage_path)
    result = analyze_document_bytes(doc.original_filename, doc.mime_type, raw_bytes)

    doc.extracted_text = result["extracted_text"] or doc.extracted_text
    doc.ai_classification = result["suggested_category_code"]
    doc.ai_extracted_data = result["extracted_entities"]
    doc.ai_confidence = result["confidence"]
    doc.ai_reviewed = False
    db.commit()

    return {
        "document_id": doc.id,
        "suggested_category_code": result["suggested_category_code"],
        "confidence": result["confidence"],
        "extraction_method": result["extraction_method"],
        "ocr_used": result["ocr_used"],
        "tesseract_available": result["tesseract_available"],
        "warnings": result["warnings"],
        "extracted_entities": result["extracted_entities"],
        "suggested_tasks": result["suggested_tasks"],
        "text_preview": (result["extracted_text"] or "")[:1200],
        "disclaimer": AI_REVIEW_DISCLAIMER,
    }


@router.post("/verify-suggestion/{document_id}")
def mark_ai_suggestion_reviewed(
    document_id: str,
    current_user: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    """Mark AI extraction/classification as reviewed by an authorized staff member or CA."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)
    doc.ai_reviewed = True
    db.commit()
    return {"document_id": doc.id, "ai_reviewed": True}


@router.get("/search")
def search_authorized_documents(
    q: str = Query(..., min_length=2),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search extracted document text & titles strictly within the requesting user's authorized scope."""
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(Document).filter(Document.is_deleted.is_(False))
    if accessible is not None:
        if not accessible:
            return {"results": [], "disclaimer": AI_REVIEW_DISCLAIMER}
        query = query.filter(Document.client_id.in_(accessible))
    if not is_internal_user(current_user):
        query = query.filter(Document.is_client_visible.is_(True))

    like = f"%{q.strip()}%"
    docs = (
        query.filter(
            (Document.title.ilike(like))
            | (Document.original_filename.ilike(like))
            | (Document.extracted_text.ilike(like))
        )
        .order_by(Document.updated_at.desc())
        .limit(50)
        .all()
    )
    return {
        "results": [
            {
                "id": d.id,
                "client_id": d.client_id,
                "title": d.title,
                "ai_classification": d.ai_classification,
                "status": d.status,
                "snippet": (d.extracted_text or "")[:240],
            }
            for d in docs
        ],
        "disclaimer": AI_REVIEW_DISCLAIMER,
    }


@router.get("/completeness/{client_id}")
def check_document_completeness(
    client_id: str,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Check uploaded documents against standard CA onboarding/compliance checklist for the client."""
    client = assert_client_access(db, current_user, client_id)
    docs = (
        db.query(Document)
        .filter(Document.client_id == client.id, Document.is_deleted.is_(False))
        .all()
    )
    cats = {c.id: c.code for c in db.query(DocumentCategory).all()}
    present_codes = set()
    for d in docs:
        if d.category_id and d.category_id in cats:
            present_codes.add(cats[d.category_id])
        if d.ai_classification:
            present_codes.add(d.ai_classification)

    required = (
        ["pan", "aadhaar", "bank_statements", "form_16", "income_tax"]
        if client.client_type == "individual"
        else ["pan", "gst_certificates", "bank_statements", "financial_statements", "company_registration", "tds_documents"]
    )
    missing = [code for code in required if code not in present_codes]
    score = round(((len(required) - len(missing)) / len(required)) * 100) if required else 100

    return {
        "client_id": client.id,
        "client_type": client.client_type,
        "completeness_percent": score,
        "present_categories": sorted(present_codes),
        "missing_categories": missing,
        "suggested_tasks": [f"Request missing {m.replace('_', ' ').title()} from client" for m in missing],
        "disclaimer": AI_REVIEW_DISCLAIMER,
    }


@router.post("/helpdesk")
def ai_tax_helpdesk(payload: ChatQueryRequest):
    """Public/portal AI tax desk assistant returning configurable practice guidance."""
    return answer_tax_helpdesk_query(payload.query)
