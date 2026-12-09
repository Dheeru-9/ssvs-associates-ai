# Testing Guide — SSVS Associates Platform

## 1. Backend API & Security Test Suite (Pytest)
Runs against an isolated temporary SQLite database and temporary private vault:
```powershell
d:\CA\.venv\Scripts\python.exe -m pytest tests -v --ignore=tests/e2e
```

### Covered Backend Suites
- `tests/test_auth_rbac.py`: Unauthenticated denials (`401`), all 6 roles login & dashboard scoping, self-registration privilege-escalation prevention, strict cross-client isolation (`403`), and role denials.
- `tests/test_clients_employees.py`: CEO employee creation, client creation, assignment access gating, and immediate revocation upon employee deactivation.
- `tests/test_documents.py`: Extension/magic-byte rejection, upload persistence across re-login, signed URL downloads, versioning (`v1` -> `v2`), CA review approval, delete authorization, and cross-client download blocking.
- `tests/test_tasks_compliance.py`: Task submission vs CA completion approval, DSC token DB persistence, and compliance approval rules.
- `tests/test_billing_reports.py`: Server-side GST calculations (CGST 9% + SGST 9%), PDF generation (`%PDF`), partial/full payments, internal-note separation from clients, and contact form + honeypot spam rejection.
- `tests/test_ai_services.py`: PyMuPDF text extraction, category classification, identifier extraction with review disclaimer, completeness checker, and authorized-only search.

## 2. Browser End-to-End Test Suite (Playwright)
Starts a live `uvicorn` server on a free local port and exercises **Journeys 1 through 6** in headless Chromium:
```powershell
# Ensure Chromium is installed once:
d:\CA\.venv\Scripts\playwright.exe install chromium

# Run E2E journeys:
d:\CA\.venv\Scripts\python.exe -m pytest tests/e2e -v
```
