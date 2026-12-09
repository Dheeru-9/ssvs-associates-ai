# SSVS Associates — CA Practice Management Platform & Corporate Portal

A full-stack Chartered Accountancy corporate website and secure internal practice management platform built with **HTML5 / CSS3 / Vanilla JavaScript**, **Python FastAPI**, and **Supabase (PostgreSQL + Auth + Private Storage + Row Level Security)**.

## Key Capabilities

1. **Corporate Website (11 Pages)**: Home, About Us, Our Team, Services (14 practice areas with confirmed vs configurable indicators), Industries We Serve, Resources (live statutory calendar, GST penalty/interest calculator, AI tax helpdesk), Contact Us (validated form + spam honeypot + DB persistence), Client Login & Registration, Staff Login, Privacy Policy, and Terms & Conditions.
2. **6-Role RBAC & Client Isolation**:
   - `ceo_admin` (CEO / Super Administrator)
   - `chartered_accountant` (Chartered Accountant)
   - `ca_employee` (CA Employee)
   - `article_assistant` (Article Assistant / CA Student)
   - `individual_client` (Individual Client)
   - `business_client` (Business / Corporate Client)
3. **Practice Management Modules**:
   - Real database-driven role dashboards
   - Employee & Department management
   - Individual & Corporate Client onboarding, contacts, and assignments
   - Permanent Document Management Vault (private Supabase Storage / local private vault, signed download URLs, versioning, CA review, soft delete)
   - Task & Review workflow
   - CA Statutory Modules: Income Tax, GST, TDS, Audit, MCA/ROC, Payroll, DSC Hardware Token Inventory, and Compliance Calendar
   - Billing & GST Tax Invoices with server-rendered downloadable PDF (`PyMuPDF`) and payment tracking
   - Client Requests, Client-Visible vs Internal-Only Communication, and Notifications
   - Local AI Document Assistance: PDF text extraction, optional Tesseract OCR, document classification, entity extraction, completeness check, and authorized-only search (all marked as suggestions requiring CA/staff review).

## Quick Start (Local Development)

```powershell
# 1. Create virtual environment & install dependencies
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

# 2. Configure environment
copy .env.example .env

# 3. Start the platform (serves API + Frontend on port 8000)
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser, or view OpenAPI docs at `http://127.0.0.1:8000/api/docs`.

## Documentation Index
- [PROJECT_ANALYSIS.md](PROJECT_ANALYSIS.md) — Initial repository & feature gap audit
- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) — Directory layout
- [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) — Phased architecture plan
- [DEVELOPMENT_PROGRESS.md](DEVELOPMENT_PROGRESS.md) — Build progress log
- [DATABASE_SETUP.md](DATABASE_SETUP.md) — Supabase PostgreSQL migrations, RLS & Storage setup
- [ENVIRONMENT_SETUP.md](ENVIRONMENT_SETUP.md) — Environment variables & local/Codespaces setup
- [SECURITY.md](SECURITY.md) — Security controls, RBAC matrix & data isolation
- [TESTING.md](TESTING.md) — Pytest & Playwright test execution guide
- [DEPLOYMENT.md](DEPLOYMENT.md) — Docker, VPS, Supabase & Codespaces deployment guide
