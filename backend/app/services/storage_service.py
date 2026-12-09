"""Private object storage abstraction using Supabase Storage with local encrypted-path fallback."""

from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
from typing import Optional

import jwt

from ..config import get_settings
from ..exceptions import AppError
from ..logging_config import logger


class StorageService:
    """Manages private document storage in Supabase Storage buckets or local private vault."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._supabase = None
        if self.settings.supabase_enabled:
            try:
                from supabase import create_client

                self._supabase = create_client(
                    self.settings.supabase_url,
                    self.settings.supabase_service_role_key,
                )
            except Exception as exc:
                logger.warning("Failed to initialize Supabase client; falling back to local private vault: %s", exc)
                self._supabase = None

    @property
    def backend_mode(self) -> str:
        return "supabase_storage" if self._supabase is not None else "local_private_vault"

    def _vault_file_path(self, bucket: str, storage_path: str) -> Path:
        vault_root = Path(self.settings.storage_local_vault).resolve()
        target = (vault_root / bucket / storage_path).resolve()
        if not str(target).startswith(str(vault_root)):
            raise AppError("Invalid storage path traversal attempt.", status_code=400, code="invalid_path")
        return target

    def upload_bytes(self, bucket: str, storage_path: str, data: bytes, mime_type: str) -> str:
        """Persist file bytes privately and return SHA-256 checksum."""
        checksum = hashlib.sha256(data).hexdigest()

        if self._supabase is not None:
            self._supabase.storage.from_(bucket).upload(
                path=storage_path,
                file=data,
                file_options={"content-type": mime_type, "upsert": "true"},
            )
            return checksum

        target = self._vault_file_path(bucket, storage_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return checksum

    def download_bytes(self, bucket: str, storage_path: str) -> bytes:
        """Retrieve raw bytes from private storage after authorization has been verified."""
        if self._supabase is not None:
            return self._supabase.storage.from_(bucket).download(storage_path)

        target = self._vault_file_path(bucket, storage_path)
        if not target.exists():
            raise AppError("Stored document binary not found.", status_code=404, code="file_missing")
        return target.read_bytes()

    def delete_object(self, bucket: str, storage_path: str) -> None:
        """Remove an object from private storage."""
        if self._supabase is not None:
            self._supabase.storage.from_(bucket).remove([storage_path])
            return

        target = self._vault_file_path(bucket, storage_path)
        if target.exists():
            target.unlink()

    def create_signed_download_url(
        self,
        *,
        bucket: str,
        storage_path: str,
        document_id: str,
        user_id: str,
        ttl_seconds: Optional[int] = None,
    ) -> str:
        """Generate a short-lived signed URL (Supabase signed URL or local signed API token URL)."""
        ttl = ttl_seconds or self.settings.signed_url_ttl_seconds
        if self._supabase is not None:
            res = self._supabase.storage.from_(bucket).create_signed_url(storage_path, ttl)
            if isinstance(res, dict):
                return res.get("signedURL") or res.get("signedUrl") or ""

        exp = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        sig = jwt.encode(
            {"doc_id": document_id, "uid": user_id, "exp": int(exp.timestamp()), "purpose": "doc_download"},
            self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm,
        )
        return f"/api/documents/{document_id}/download?token={sig}"


def get_storage_service() -> StorageService:
    """Return a configured StorageService instance."""
    return StorageService()
