# Deployment Guide — SSVS Associates Platform

> [!IMPORTANT]
> Confidential client tax and financial records should **never** be hosted on untrusted free-tier public sandboxes without proper encryption, TLS, backups, and access controls. Use a hardened Docker-capable VPS / managed cloud container service paired with a paid/managed Supabase project.

## 1. Prepare Supabase
1. Create a Supabase project in your target compliance region.
2. Execute SQL migrations `supabase/migrations/001_initial_schema.sql` through `004_seed_defaults.sql` in order.
3. Verify `client-documents` and `firm-invoices` buckets exist and have `public = false`.
4. Copy the PostgreSQL connection URI, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_JWT_SECRET`.

## 2. Configure Production Environment
Create `.env` from `.env.example`:
- Set `APP_ENV=production`
- Set `DEMO_MODE=false`
- Set a strong unique `JWT_SECRET_KEY` (at least 48 random characters)
- Set `DATABASE_URL` to your Supabase Postgres URI with `?sslmode=require`
- Set `CORS_ORIGINS` to your exact HTTPS domain (e.g. `["https://portal.ssvsassociates.in"]`)

## 3. Deploy with Docker Compose (VPS)
```bash
docker compose build
docker compose up -d
```
- `frontend` (Nginx) listens on port `8080` (place behind Caddy/Nginx/Cloudflare TLS terminator on port `443`) and proxies `/api/` to `backend:8000`.
- `backend` includes `tesseract-ocr`, `PyMuPDF`, and health checks at `/api/health`.

## 4. Split Hosting Option (Static Frontend + FastAPI Container)
- Host `index.html` and `frontend/` on a static CDN/host if desired, pointing API requests to your HTTPS FastAPI backend with `CORS_ORIGINS` configured; or serve everything directly from FastAPI / Docker Nginx as configured in `docker-compose.yml`.

## 5. Post-Deployment Firm Onboarding
1. Create the initial CEO/Admin account securely in Supabase Auth + `profiles` (do **not** enable `DEMO_MODE=true` in production).
2. Log in as CEO Admin, open **Admin & Audit Logs**, and update `firm_profile` (verified office addresses, phone, email, GSTIN, ICAI FRN, and confirmed service offerings).
