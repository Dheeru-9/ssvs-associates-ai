"""Application configuration loaded from environment variables."""

from functools import lru_cache
import secrets
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "SSVS Associates CA Practice Management Platform"
    app_version: str = "1.0.0"
    app_env: str = "development"
    debug: bool = False
    demo_mode: bool = True

    # Database: PostgreSQL (Supabase) or local SQLite fallback for offline dev/tests
    database_url: str = "sqlite:///./backend/ssvs_local.db"

    # Security / JWT
    jwt_secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # Supabase Configuration (server-side only for service_role_key)
    supabase_url: Optional[str] = None
    supabase_anon_key: Optional[str] = None
    supabase_service_role_key: Optional[str] = None
    supabase_jwt_secret: Optional[str] = None
    supabase_storage_bucket: str = "client-documents"
    supabase_invoice_bucket: str = "firm-invoices"

    # Storage & Uploads
    storage_local_vault: str = "backend/storage_vault"
    max_upload_size_bytes: int = 26_214_400  # 25 MB
    signed_url_ttl_seconds: int = 300

    # CORS
    cors_origins: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    @property
    def supabase_enabled(self) -> bool:
        """Return True when Supabase URL and service key are configured."""
        return bool(self.supabase_url and self.supabase_service_role_key)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
