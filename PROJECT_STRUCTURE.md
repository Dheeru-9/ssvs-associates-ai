# Project Structure — SSVS Associates Platform

Preserving the existing HTML5 / CSS3 / Vanilla JavaScript frontend philosophy and static entry point (`index.html`) while introducing a clean, production-grade FastAPI backend, Supabase database migrations, local AI/OCR services, automated test suites, and containerization.

```text
d:\CA\
├── .devcontainer/
│   ├── devcontainer.json          # GitHub Codespaces config (Python 3.12 + Node + FastAPI/Playwright)
│   └── icon.svg
├── .github/                       # (Optional CI workflow templates if needed)
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI application entrypoint, middleware, static serving, OpenAPI
│   │   ├── config.py              # Pydantic Settings loading environment variables safely
│   │   ├── database.py            # SQLAlchemy async/sync engine + Supabase client factory
│   │   ├── dependencies.py        # Auth JWT verification, current user, 6-role RBAC & client-isolation guards
│   │   ├── exceptions.py          # Centralized safe exception handlers & error schemas
│   │   ├── logging_config.py      # Structured application & audit logging
│   │   ├── models/                # SQLAlchemy ORM models matching PostgreSQL/Supabase schema
│   │   │   ├── __init__.py
│   │   │   ├── user.py            # profiles, roles, permissions, employees, departments
│   │   │   ├── client.py          # clients, companies, client_contacts, client_assignments
│   │   │   ├── document.py        # document_categories, documents, document_versions
│   │   │   ├── task.py            # tasks, task_comments
│   │   │   ├── compliance.py      # compliance_records, compliance_deadlines, tax_records, audit_records, dsc_tokens, payroll_records
│   │   │   ├── billing.py         # invoices, invoice_items, payments
│   │   │   ├── communication.py   # client_requests, messages, notifications
│   │   │   └── system.py          # activity_logs, system_settings, contact_inquiries
│   │   ├── schemas/               # Pydantic v2 request/response validation schemas
│   │   ├── routers/               # Logical FastAPI REST routers
│   │   │   ├── auth.py            # Login, register/invite, token refresh, profile, password/session
│   │   │   ├── public.py          # Public firm info, services, team, contact form submission
│   │   │   ├── dashboard.py       # Role-specific real-database dashboard metrics
│   │   │   ├── employees.py       # Employees, departments, designations, activation, logs
│   │   │   ├── clients.py         # Individual & corporate clients, contacts, assignments, checklists
│   │   │   ├── documents.py       # Upload, download (signed URLs), preview, versions, rename, delete, search
│   │   │   ├── tasks.py           # Tasks CRUD, status workflow, comments, review approval/rejection
│   │   │   ├── compliance.py      # Income Tax, GST, TDS, Audit, MCA/ROC, Payroll, DSC Inventory, Calendar
│   │   │   ├── billing.py         # Invoices, line items, GST calc, payment recording, PDF generation
│   │   │   ├── communication.py   # Client requests, internal notes vs client messages, notifications
│   │   │   ├── reports.py         # Role-scoped operational, compliance, workload, and revenue reports
│   │   │   ├── ai.py              # Local PDF extraction, OCR, classification, completeness, advisory chat
│   │   │   └── admin.py           # System settings, permissions matrix, audit logs
│   │   └── services/
│   │       ├── supabase_service.py # Supabase Auth + Private Storage bucket signed URLs / uploads
│   │       ├── storage_service.py  # Storage abstraction (Supabase Storage primary + local test/dev vault)
│   │       ├── pdf_invoice.py      # Downloadable tax invoice PDF generator (PyMuPDF / ReportLab-free pure fitz)
│   │       ├── ai_document.py      # PyMuPDF text extraction, Tesseract OCR, classifier, entity extractor
│   │       └── audit_service.py    # Central activity_logs recorder
│   ├── requirements.txt
│   └── seed.py                    # Idempotent initial roles, categories, settings & demo accounts script
├── frontend/
│   ├── css/
│   │   └── app.css                # Design system tokens, responsive tables, modals, print styles
│   └── js/
│       ├── api.js                 # Fetch client with auth headers, error handling, loading states
│       ├── auth.js                # Session state, login/logout, role routing, token management
│       ├── components.js          # Reusable UI helpers (safe DOM escaping, modals, toasts, pagination, tables)
│       ├── public.js              # Public website pages (Home, About, Team, Services, Industries, Resources, Contact, Legal)
│       ├── dashboard.js           # Shared layout (sidebar, header, notifications) + 6 role dashboards
│       └── modules/
│           ├── clients.js         # Client & corporate profile management
│           ├── employees.js       # Employee, department & assignment management
│           ├── documents.js       # Permanent Document Vault (upload, folders, versions, preview, signed download)
│           ├── tasks.js           # Task board, filters, comments, CA review workflow
│           ├── compliance.js      # IT, GST, TDS, Audit, MCA/ROC, Payroll, DSC Tokens, Calendar
│           ├── billing.js         # Invoices builder, GST breakdown, PDF download, payment history
│           ├── communication.js   # Client requests, threaded messaging, internal vs external notes
│           ├── reports.js         # Database-driven reports & analytics
│           └── ai_assistant.js    # Document AI extraction, completeness check & CA helpdesk
├── supabase/
│   └── migrations/
│       ├── 001_initial_schema.sql # Normalized PostgreSQL tables, FKs, indexes, triggers
│       ├── 002_rls_policies.sql   # Helper functions & strict Row Level Security policies for all 6 roles
│       ├── 003_storage_buckets.sql# Private 'client-documents' & 'firm-invoices' buckets + storage RLS
│       └── 004_seed_defaults.sql  # Default roles, permissions, document categories, system settings
├── tests/
│   ├── conftest.py                # Isolated DB & client fixtures for all 6 user roles
│   ├── test_auth_rbac.py          # Auth, role permissions & client isolation security tests
│   ├── test_clients_employees.py  # Employee & client CRUD, assignments, activation
│   ├── test_documents.py          # Upload, validation, persistence, versioning, download, isolation
│   ├── test_tasks_compliance.py   # Tasks workflow, review approval, IT/GST/TDS/Audit/MCA/Payroll/DSC
│   ├── test_billing_reports.py    # Invoice GST math, payments, PDF download, reports, contact form
│   ├── test_ai_services.py        # PDF text extraction, classification, completeness checks
│   └── e2e/
│       └── test_user_journeys.py  # Playwright E2E tests covering Journeys 1 through 6
├── index.html                     # Public website + unified SSVS Associates platform shell (Vanilla HTML/JS)
├── Dockerfile.backend             # Production Python 3.12 FastAPI + PyMuPDF + Tesseract image
├── Dockerfile.frontend            # Nginx static frontend + API reverse proxy image
├── docker-compose.yml             # Full-stack local/VPS composition
├── .dockerignore
├── .env.example
├── .gitignore
├── PROJECT_ANALYSIS.md
├── PROJECT_STRUCTURE.md
├── IMPLEMENTATION_PLAN.md
├── DEVELOPMENT_PROGRESS.md
├── README.md
├── DATABASE_SETUP.md
├── ENVIRONMENT_SETUP.md
├── SECURITY.md
├── TESTING.md
└── DEPLOYMENT.md
```
