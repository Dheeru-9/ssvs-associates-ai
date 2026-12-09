"""Permanent Document Management System using private Supabase Storage / local private vault."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, status, UploadFile
from fastapi.security import HTTPAuthorizationCredentials
import jwt
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..dependencies import (
    assert_client_access,
    bearer_scheme,
    get_accessible_client_ids,
    get_client_ip,
    get_current_user,
    is_internal_user,
    require_roles,
)
from ..models.client import Client
from ..models.document import Document, DocumentCategory, DocumentVersion
from ..models.user import Profile
from ..schemas.common import DocumentReviewRequest, DocumentUpdateRequest
from ..services.ai_document import analyze_document_bytes
from ..services.audit_service import notify_user, record_activity
from ..services.security import decode_access_token, validate_upload_file
from ..services.storage_service import get_storage_service

router = APIRouter(prefix="/api/documents", tags=["Document Management"])


def _serialize_doc(doc: Document) -> dict:
    return {
        "id": doc.id,
        "client_id": doc.client_id,
        "category_id": doc.category_id,
        "category_code": doc.category.code if doc.category else None,
        "category_name": doc.category.name if doc.category else None,
        "folder_path": doc.folder_path,
        "title": doc.title,
        "original_filename": doc.original_filename,
        "mime_type": doc.mime_type,
        "file_size_bytes": doc.file_size_bytes,
        "checksum_sha256": doc.checksum_sha256,
        "description": doc.description,
        "status": doc.status,
        "current_version": doc.current_version,
        "uploaded_by": doc.uploaded_by,
        "reviewed_by": doc.reviewed_by,
        "reviewed_at": doc.reviewed_at.isoformat() if doc.reviewed_at else None,
        "review_notes": doc.review_notes,
        "ai_classification": doc.ai_classification,
        "ai_extracted_data": doc.ai_extracted_data,
        "ai_confidence": float(doc.ai_confidence) if doc.ai_confidence is not None else None,
        "ai_reviewed": doc.ai_reviewed,
        "is_client_visible": doc.is_client_visible,
        "created_at": doc.created_at.isoformat(),
        "updated_at": doc.updated_at.isoformat(),
        "versions": [
            {
                "id": v.id,
                "version_number": v.version_number,
                "file_size_bytes": v.file_size_bytes,
                "uploaded_by": v.uploaded_by,
                "change_notes": v.change_notes,
                "created_at": v.created_at.isoformat(),
            }
            for v in (doc.versions or [])
        ],
    }


@router.get("/categories")
def list_document_categories(
    _: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return available document categories."""
    cats = db.query(DocumentCategory).order_by(DocumentCategory.sort_order.asc()).all()
    return [
        {"id": c.id, "code": c.code, "name": c.name, "description": c.description}
        for c in cats
    ]


@router.get("")
def list_documents(
    client_id: Optional[str] = None,
    category_id: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    q: Optional[str] = None,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List authorized documents with client isolation and search/type filtering."""
    accessible = get_accessible_client_ids(db, current_user)
    query = db.query(Document).filter(Document.is_deleted.is_(False))

    if accessible is not None:
        if not accessible:
            return []
        query = query.filter(Document.client_id.in_(accessible))

    if not is_internal_user(current_user):
        query = query.filter(Document.is_client_visible.is_(True))

    if client_id:
        assert_client_access(db, current_user, client_id)
        query = query.filter(Document.client_id == client_id)
    if category_id:
        query = query.filter(Document.category_id == category_id)
    if status_filter:
        query = query.filter(Document.status == status_filter)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Document.title.ilike(like))
            | (Document.original_filename.ilike(like))
            | (Document.description.ilike(like))
            | (Document.extracted_text.ilike(like))
        )

    docs = query.order_by(Document.updated_at.desc()).limit(200).all()
    return [_serialize_doc(d) for d in docs]


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    client_id: Optional[str] = Form(default=None),
    category_id: Optional[str] = Form(default=None),
    folder_path: str = Form(default="/"),
    title: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    is_client_visible: bool = Form(default=True),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a document to private Supabase/local storage and persist metadata + v1 version."""
    accessible = get_accessible_client_ids(db, current_user)
    target_client_id = client_id
    if not target_client_id:
        if not is_internal_user(current_user) and accessible:
            target_client_id = accessible[0]
        else:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="client_id is required.")

    client = assert_client_access(db, current_user, target_client_id)

    raw_bytes = await file.read()
    safe_name, resolved_mime = validate_upload_file(file.filename or "upload.pdf", file.content_type, raw_bytes)

    doc_id = str(uuid.uuid4())
    storage = get_storage_service()
    bucket = storage.settings.supabase_storage_bucket
    storage_path = f"{client.id}/{doc_id}/v1_{safe_name}"
    checksum = storage.upload_bytes(bucket, storage_path, raw_bytes, resolved_mime)

    # Local AI extraction & classification suggestion (never auto-approves)
    ai_result = analyze_document_bytes(safe_name, resolved_mime, raw_bytes)
    resolved_cat_id = category_id or None
    if not resolved_cat_id and ai_result.get("suggested_category_code"):
        cat = db.query(DocumentCategory).filter(DocumentCategory.code == ai_result["suggested_category_code"]).first()
        if cat:
            resolved_cat_id = cat.id

    doc = Document(
        id=doc_id,
        client_id=client.id,
        category_id=resolved_cat_id,
        folder_path=folder_path.strip() or "/",
        title=(title or safe_name).strip(),
        original_filename=safe_name,
        storage_bucket=bucket,
        storage_path=storage_path,
        mime_type=resolved_mime,
        file_size_bytes=len(raw_bytes),
        checksum_sha256=checksum,
        description=description,
        status="pending_review" if not is_internal_user(current_user) else "uploaded",
        current_version=1,
        uploaded_by=current_user.id,
        extracted_text=ai_result.get("extracted_text") or None,
        ai_classification=ai_result.get("suggested_category_code"),
        ai_extracted_data=ai_result.get("extracted_entities"),
        ai_confidence=ai_result.get("confidence"),
        ai_reviewed=False,
        is_client_visible=True if not is_internal_user(current_user) else is_client_visible,
    )
    db.add(doc)
    db.flush()

    db.add(
        DocumentVersion(
            document_id=doc.id,
            version_number=1,
            storage_path=storage_path,
            file_size_bytes=len(raw_bytes),
            mime_type=resolved_mime,
            checksum_sha256=checksum,
            uploaded_by=current_user.id,
            change_notes="Initial upload",
        )
    )

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="document.uploaded",
        entity_type="document",
        entity_id=doc.id,
        client_id=client.id,
        details={"filename": safe_name, "size": len(raw_bytes), "storage_mode": storage.backend_mode},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.post("/{document_id}/versions", status_code=status.HTTP_201_CREATED)
async def upload_document_version(
    document_id: str,
    request: Request,
    file: UploadFile = File(...),
    change_notes: Optional[str] = Form(default=None),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a new version of an existing authorized document."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)

    raw_bytes = await file.read()
    safe_name, resolved_mime = validate_upload_file(file.filename or doc.original_filename, file.content_type, raw_bytes)

    next_ver = doc.current_version + 1
    storage = get_storage_service()
    storage_path = f"{doc.client_id}/{doc.id}/v{next_ver}_{safe_name}"
    checksum = storage.upload_bytes(doc.storage_bucket, storage_path, raw_bytes, resolved_mime)

    doc.current_version = next_ver
    doc.storage_path = storage_path
    doc.original_filename = safe_name
    doc.mime_type = resolved_mime
    doc.file_size_bytes = len(raw_bytes)
    doc.checksum_sha256 = checksum
    doc.status = "pending_review"

    db.add(
        DocumentVersion(
            document_id=doc.id,
            version_number=next_ver,
            storage_path=storage_path,
            file_size_bytes=len(raw_bytes),
            mime_type=resolved_mime,
            checksum_sha256=checksum,
            uploaded_by=current_user.id,
            change_notes=change_notes or f"Version {next_ver} upload",
        )
    )
    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="document.version_uploaded",
        entity_type="document",
        entity_id=doc.id,
        client_id=doc.client_id,
        details={"version": next_ver, "filename": safe_name},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.get("/{document_id}")
def get_document_detail(
    document_id: str,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get document metadata, version history, and AI suggestions."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)
    if not is_internal_user(current_user) and not doc.is_client_visible:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Document is restricted to internal staff.")
    return _serialize_doc(doc)


@router.get("/{document_id}/signed-url")
def get_document_signed_url(
    document_id: str,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a short-lived signed download URL for an authorized document."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)
    if not is_internal_user(current_user) and not doc.is_client_visible:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    storage = get_storage_service()
    url = storage.create_signed_download_url(
        bucket=doc.storage_bucket,
        storage_path=doc.storage_path,
        document_id=doc.id,
        user_id=current_user.id,
    )
    return {"signed_url": url, "expires_in_seconds": storage.settings.signed_url_ttl_seconds}


@router.get("/{document_id}/download")
def download_document(
    document_id: str,
    request: Request,
    inline: bool = False,
    token: Optional[str] = None,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Stream private document binary after authenticating Bearer token or short-lived signed token."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    user: Optional[Profile] = None
    if credentials and credentials.credentials:
        claims = decode_access_token(credentials.credentials)
        user = db.query(Profile).filter(Profile.id == str(claims.get("sub")), Profile.is_active.is_(True)).first()
    elif token:
        settings = get_settings()
        try:
            claims = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
            if claims.get("purpose") == "doc_download" and claims.get("doc_id") == document_id:
                user = db.query(Profile).filter(Profile.id == str(claims.get("uid")), Profile.is_active.is_(True)).first()
        except jwt.PyJWTError:
            user = None

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required to download.")

    assert_client_access(db, user, doc.client_id)
    if not is_internal_user(user) and not doc.is_client_visible:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    storage = get_storage_service()
    content = storage.download_bytes(doc.storage_bucket, doc.storage_path)

    record_activity(
        db,
        actor_id=user.id,
        actor_role=user.role_code,
        action="document.downloaded",
        entity_type="document",
        entity_id=doc.id,
        client_id=doc.client_id,
        ip_address=get_client_ip(request),
    )
    db.commit()

    disposition = "inline" if inline else "attachment"
    return Response(
        content=content,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="{doc.original_filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.patch("/{document_id}")
def update_document_metadata(
    document_id: str,
    payload: DocumentUpdateRequest,
    request: Request,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Rename, categorize, move folder, or update description of an authorized document."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)

    if not is_internal_user(current_user) and doc.uploaded_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Clients may only edit documents they uploaded.")

    if payload.title is not None:
        doc.title = payload.title.strip()
    if payload.folder_path is not None:
        doc.folder_path = payload.folder_path.strip() or "/"
    if payload.category_id is not None:
        doc.category_id = payload.category_id or None
    if payload.description is not None:
        doc.description = payload.description
    if payload.is_client_visible is not None and is_internal_user(current_user):
        doc.is_client_visible = payload.is_client_visible

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="document.updated",
        entity_type="document",
        entity_id=doc.id,
        client_id=doc.client_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.post("/{document_id}/review")
def review_document(
    document_id: str,
    payload: DocumentReviewRequest,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """Approve or reject a submitted document (CEO or Chartered Accountant only)."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)

    doc.status = payload.status
    doc.reviewed_by = current_user.id
    doc.reviewed_at = datetime.now(timezone.utc)
    doc.review_notes = payload.review_notes

    if doc.uploaded_by != current_user.id:
        notify_user(
            db,
            recipient_id=doc.uploaded_by,
            title=f"Document {payload.status.replace('_', ' ').title()}",
            message=f"'{doc.title}' was marked {payload.status} by {current_user.full_name}.",
            category="document",
            link_path="documents",
        )

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action=f"document.{payload.status}",
        entity_type="document",
        entity_id=doc.id,
        client_id=doc.client_id,
        details={"notes": payload.review_notes},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """Soft-delete an authorized document (CEO or CA only)."""
    doc = db.query(Document).filter(Document.id == document_id, Document.is_deleted.is_(False)).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    assert_client_access(db, current_user, doc.client_id)

    doc.is_deleted = True
    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="document.deleted",
        entity_type="document",
        entity_id=doc.id,
        client_id=doc.client_id,
        details={"title": doc.title},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"status": "deleted", "id": doc.id}
