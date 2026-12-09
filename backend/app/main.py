"""FastAPI main application entrypoint for SSVS Associates CA Practice Management Platform."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import get_settings
from .database import Base, SessionLocal, engine, get_db
from .exceptions import register_exception_handlers
from .logging_config import logger
from .routers import (
    admin,
    ai,
    auth,
    billing,
    clients,
    communication,
    compliance,
    dashboard,
    documents,
    employees,
    public,
    reports,
    tasks,
)
from .seed import seed_defaults
from .services.ai_document import is_tesseract_available
from .services.storage_service import get_storage_service

ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT_DIR / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema (if local/clean) and idempotent reference seed data."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_defaults(db)
        logger.info("SSVS Associates backend initialized (storage=%s).", get_storage_service().backend_mode)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Secure CA Practice Management Platform & Corporate Portal for SSVS Associates.",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_headers_middleware(request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    register_exception_handlers(app)

    # Register API routers
    for router_module in (
        auth,
        public,
        dashboard,
        employees,
        clients,
        documents,
        tasks,
        compliance,
        billing,
        communication,
        reports,
        ai,
        admin,
    ):
        app.include_router(router_module.router)

    @app.get("/api/health", tags=["Health"])
    def health_check(db: Session = Depends(get_db)):
        db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "app": settings.app_name,
            "environment": settings.app_env,
            "storage_mode": get_storage_service().backend_mode,
            "supabase_configured": settings.supabase_enabled,
            "tesseract_available": is_tesseract_available(),
        }

    # Serve modular frontend assets and index.html
    if FRONTEND_DIR.exists():
        app.mount("/frontend", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(str(ROOT_DIR / "index.html"))

    return app


app = create_app()
