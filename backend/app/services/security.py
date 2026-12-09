"""Password hashing, JWT creation/verification, and file upload security helpers."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
from pathlib import Path
import re
import secrets
from typing import Any, Dict, Optional

import jwt

from ..config import get_settings
from ..exceptions import AppError

PBKDF2_ITERATIONS = 310_000

ALLOWED_EXTENSIONS = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".csv": "text/csv",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".zip": "application/zip",
}

ALLOWED_MIME_TYPES = set(ALLOWED_EXTENSIONS.values()) | {"text/plain", "application/octet-stream"}


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    if len(password) < 8:
        raise AppError("Password must be at least 8 characters long.", status_code=422)
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        scheme, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def create_access_token(
    subject: str,
    role_code: str,
    email: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed HS256 JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload = {
        "sub": subject,
        "role": role_code,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "iss": "ssvs-associates-platform",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Verify a local JWT or Supabase JWT token and return claims."""
    settings = get_settings()
    secrets_to_try = [settings.jwt_secret_key]
    if settings.supabase_jwt_secret:
        secrets_to_try.append(settings.supabase_jwt_secret)

    last_error: Exception | None = None
    for secret in secrets_to_try:
        try:
            return jwt.decode(
                token,
                secret,
                algorithms=[settings.jwt_algorithm],
                options={"verify_aud": False},
            )
        except jwt.PyJWTError as exc:
            last_error = exc

    raise AppError(
        f"Invalid or expired authentication token ({type(last_error).__name__ if last_error else 'AuthError'}).",
        status_code=401,
        code="invalid_token",
    )


def sanitize_filename(filename: str) -> str:
    """Strip path traversal and unsafe characters from an uploaded filename."""
    base = Path(filename or "document.bin").name
    cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base).strip()
    return cleaned or "document.bin"


def validate_upload_file(filename: str, content_type: Optional[str], data: bytes) -> tuple[str, str]:
    """Validate file size, extension, and basic magic bytes for secure document ingestion."""
    settings = get_settings()
    if not data:
        raise AppError("Uploaded file is empty.", status_code=422, code="empty_file")
    if len(data) > settings.max_upload_size_bytes:
        raise AppError("File exceeds maximum allowed size of 25 MB.", status_code=413, code="file_too_large")

    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise AppError(
            f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            status_code=422,
            code="unsupported_file_type",
        )

    expected_mime = ALLOWED_EXTENSIONS[ext]
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise AppError(f"Disallowed MIME type '{content_type}'.", status_code=422, code="unsupported_mime")

    # Magic signature checks for common high-risk types
    if ext == ".pdf" and not data.lstrip().startswith(b"%PDF"):
        raise AppError("Invalid PDF signature.", status_code=422, code="invalid_file_signature")
    if ext == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AppError("Invalid PNG signature.", status_code=422, code="invalid_file_signature")
    if ext in {".jpg", ".jpeg"} and not data.startswith(b"\xff\xd8\xff"):
        raise AppError("Invalid JPEG signature.", status_code=422, code="invalid_file_signature")
    if ext in {".zip", ".xlsx", ".docx"} and not data.startswith(b"PK"):
        raise AppError("Invalid archive/Office OpenXML signature.", status_code=422, code="invalid_file_signature")

    resolved_mime = expected_mime if not content_type or content_type == "application/octet-stream" else content_type
    return safe_name, resolved_mime
