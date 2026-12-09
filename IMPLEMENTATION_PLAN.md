# Implementation Plan — SSVS Associates CA Practice Management Platform

## Guiding Architectural Decisions
1. **Preserve & Upgrade Frontend**: Keep `index.html` and the existing HTML5 + Tailwind + FontAwesome + Vanilla JavaScript architecture (enhanced with structured ES modules in `frontend/js/` and custom CSS in `frontend/css/app.css`). No React/Vue/Angular migration.
2. **Backend & Data Persistence**: Python 3.12 + FastAPI + SQLAlchemy 2.0 + Pydantic v2, designed natively for **Supabase PostgreSQL + Supabase Auth + Private Supabase Storage**.
   - When `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` are configured, the backend verifies Supabase JWTs / authenticates against Supabase Auth, persists to Supabase Postgres (`DATABASE_URL`), and stores encrypted/private documents in private Supabase Storage buckets with short-lived signed URLs.
   - When running offline/locally without live Supabase credentials (such as local dev or CI testing), the identical SQLAlchemy schema, Argon2/PBKDF2-HMAC signed JWT auth, and private filesystem object vault (`backend/storage_vault/` — gitignored) operate seamlessly so 100% of features, persistence, and security tests execute with zero fake data.
3. **Strict 6-Role RBAC & Client Isolation**:
   - `ceo_admin`: Full firm visibility, employee/client/department management, settings, permissions, audit logs, financial reports.
   - `chartered_accountant`: Assigned clients, tax/audit/compliance management, task assignment, document review & approval/rejection, client communication.
   - `ca_employee`: Assigned clients & tasks, upload/organize documents, working papers, submit for CA review. Restricted from firm-wide payroll/admin settings and unassigned clients.
   - `article_assistant`: Assigned tasks & working papers, document upload/preparation under supervision, compliance deadlines. Cannot delete documents, approve filings, or view billing/admin settings.
   - `individual_client`: Personal dashboard, own documents upload/download, own tasks/requests, own compliance status, own invoices, profile updates.
   - `business_client`: Company profile, authorized contacts, GST/TDS/Accounting/Audit/MCA-ROC document views, compliance calendar, invoices, requests.
   - **Enforcement**: Every API route validates user identity from server-verified JWT + database profile, enforces role permissions, and scopes queries by `client_id` / `client_assignments`. PostgreSQL RLS policies enforce the exact same boundaries in Supabase.

---

## Phased Delivery Roadmap

### Phase 1: Repository Inspection & Documentation *(In Progress)*
- Inspect `d:\CA` and existing `index.html`.
- Install Python 3.12 runtime.
- Produce `PROJECT_ANALYSIS.md`, `PROJECT_STRUCTURE.md`, `IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_PROGRESS.md`.

### Phase 2: Database Design & Supabase Migrations
- Design normalized PostgreSQL schema in `supabase/migrations/001_initial_schema.sql`:
  - Core identity: `roles`, `permissions`, `role_permissions`, `profiles`, `departments`, `employees`
  - Clients: `clients`, `companies`, `client_contacts`, `client_assignments`
  - Documents: `document_categories`, `documents`, `document_versions`
  - Tasks: `tasks`, `task_comments`
  - CA Practice & Compliance: `compliance_records`, `compliance_deadlines`, `tax_records`, `audit_records`, `dsc_tokens`, `payroll_records`
  - Billing: `invoices`, `invoice_items`, `payments`
  - Communication & Governance: `client_requests`, `messages`, `notifications`, `activity_logs`, `system_settings`, `contact_inquiries`
- Author `002_rls_policies.sql`, `003_storage_buckets.sql`, `004_seed_defaults.sql`.

### Phase 3: Backend Core, Auth & Security Middleware
- Implement `backend/app/config.py`, `database.py`, `exceptions.py`, `logging_config.py`, `dependencies.py`.
- Implement Supabase Auth + local HS256 JWT fallback, password hashing (PBKDF2/bcrypt via stdlib/passlib), RBAC dependency decorators, file upload validation (extension allowlist, magic/MIME check, size limit 25MB), and audit logging.

### Phase 4: Public-Facing Corporate Website
- Upgrade `index.html` + `frontend/js/public.js` to provide all 11 pages/views:
  1. Home (Hero, Firm Intro, Core Services, Why SSVS, Team Preview, Industries, Contact CTA)
  2. About Us (Mission, ICAI ethics, practice governance, editable firm details)
  3. Our Team (Partners, CAs, Audit & Tax managers — editable placeholders where unconfirmed)
  4. Services (Dedicated sections for all 14 service lines, clearly marking confirmed vs configurable offerings)
  5. Industries We Serve (IT/SaaS, Manufacturing, Healthcare, Real Estate/Infra, Retail/E-Commerce, Startups/LLPs)
  6. Resources (Compliance Guides, GST Penalty Calculator, Document Checklists, Tax Due Date Lookup)
  7. Contact Us (Validated form backed by `POST /api/public/contact`, honeypot spam protection, office details & map placeholder)
  8. Client Login & 9. Employee Login (Dedicated role-aware entry points + demo credentials banner for local evaluation only when `DEMO_MODE=true`)
  10. Privacy Policy & 11. Terms and Conditions

### Phase 5: Core Practice Management Modules (Backend + Frontend)
- Role-specific Dashboards (`GET /api/dashboard/overview`) backed by real DB queries.
- Employee Management (`/api/employees`, departments, activation/deactivation, activity logs).
- Client Management (`/api/clients`, individual & corporate, contacts, CA/employee assignments, onboarding checklist).
- Permanent Document Management (`/api/documents`, private storage bucket/vault, category folders, search/filter, rename, versioning, preview, signed download, status workflow, activity log).
- Task Management (`/api/tasks`, priority, deadlines, attachments, comments, review/approve/reject, overdue detection).

### Phase 6: CA Specialized Compliance Modules
- Income Tax, GST (GSTR-1/3B/reconciliation), TDS, Audit (checklists/working papers/evidence), MCA/ROC, Payroll (salary components/payslips/approval), DSC Token Inventory (upgraded from `index.html` to DB-backed), and Compliance Calendar.
- Explicit human-review requirement on all statutory records; zero false claims of automated government portal filing.

### Phase 7: Billing, Communication, Notifications & Reports
- Billing & Invoices: Sequential invoice numbers, multi-line items, automated CGST/SGST or IGST calculation, payment status & history, real downloadable PDF invoice generated server-side via PyMuPDF (`fitz`).
- Communication: Client requests, client-visible threads vs internal firm-only notes, notifications bell.
- Reports & Analytics: Client summary, employee workload, task completion, pending documents, compliance status, overdue work, invoice & revenue summary.

### Phase 8: Local AI & Document Automation
- `PyMuPDF` PDF text extraction + `Tesseract OCR` (when installed) / `Pillow` image preprocessing.
- Rule + TF-IDF/keyword document classifier (PAN, Aadhaar, GST Certificate, Form 16, Bank Statement, Invoice, Audit Report, etc.).
- Regex/pattern information extractor (PAN, GSTIN, TAN, CIN, dates, invoice totals) marked explicitly as **"AI Suggestion — Requires CA/Employee Review"**.
- Full-text search across *authorized* documents only, document completeness checker, task suggestions, and AI tax helpdesk endpoint upgraded from the original WhatsApp chat widget.

### Phase 9: Automated Testing & Debugging
- Backend Pytest suite (`tests/test_*.py`) testing auth, RBAC, client isolation, persistence, calculations, AI extraction, and negative security cases.
- Browser Playwright suite (`tests/e2e/test_user_journeys.py`) executing Journeys 1 through 6 against a live FastAPI server.
- Fix all discovered bugs and re-run full test suites after final edits.

### Phase 10: Docker, Codespaces & Deployment Documentation
- Create `Dockerfile.backend`, `Dockerfile.frontend`, `docker-compose.yml`, `.dockerignore`, `.env.example`, updated `.devcontainer/devcontainer.json`, and complete documentation (`README.md`, `DATABASE_SETUP.md`, `ENVIRONMENT_SETUP.md`, `SECURITY.md`, `TESTING.md`, `DEPLOYMENT.md`).
