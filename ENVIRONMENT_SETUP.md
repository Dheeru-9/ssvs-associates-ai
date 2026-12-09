# Environment Setup Guide

## Required Tools
- **Python**: 3.12+
- **Node.js**: 20+ (optional, useful for tooling)
- **Tesseract OCR** *(optional)*: Enables OCR on scanned PDFs/images (`tesseract-ocr` on Linux/Docker or Tesseract Windows installer). Without Tesseract, embedded PDF text extraction via PyMuPDF and image validation via Pillow still operate normally.

## Environment Variables (`.env`)

Copy `.env.example` to `.env`:

| Variable | Required in Prod | Description |
|---|---|---|
| `APP_ENV` | Yes | `development`, `test`, or `production` |
| `DEMO_MODE` | Yes | Set `false` in production; `true` enables demo quick-fill hints locally |
| `JWT_SECRET_KEY` | Yes | Long random secret used to sign JWTs & local signed download URLs |
| `DATABASE_URL` | Yes | Supabase PostgreSQL connection URI (or `sqlite:///./backend/ssvs_local.db` locally) |
| `SUPABASE_URL` | Prod | Your Supabase project URL |
| `SUPABASE_ANON_KEY` | Prod | Supabase public anon key (used only server-side for password sign-in check) |
| `SUPABASE_SERVICE_ROLE_KEY` | Prod | Server-only service role key for private bucket upload & signed URLs |
| `SUPABASE_JWT_SECRET` | Prod | Supabase JWT secret for verifying Supabase-issued tokens |
| `SUPABASE_STORAGE_BUCKET` | No | Defaults to `client-documents` |
| `MAX_UPLOAD_SIZE_BYTES` | No | Defaults to `26214400` (25 MB) |
| `CORS_ORIGINS` | Yes | JSON array of allowed frontend origins |

## GitHub Codespaces Setup
1. Open the repository in GitHub Codespaces (`.devcontainer/devcontainer.json` automatically installs Python 3.12, `tesseract-ocr`, Python dependencies, and copies `.env.example` to `.env`).
2. Start the server:
   ```bash
   uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
   ```
3. Open forwarded port `8000`.
