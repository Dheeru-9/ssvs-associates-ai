# Project Analysis — SSVS Associates CA Practice Management Platform

## 1. Repository & Environment Inspection Summary

- **Repository URL**: `https://github.com/Dheeru-9/ssvs-associates-ai` (cloned into `d:\CA`, branch `main`)
- **Latest Existing Commit**: `09ecfa7` — *"Add interactive professional CA firm portals and tools"*
- **Existing Files Observed**:
  - `index.html` (940 lines, 64,456 bytes) — Single-file HTML5/CSS3/Vanilla JS prototype
  - `README.md` — Default GitHub Codespaces Jupyter template README (not updated for SSVS Associates)
  - `.devcontainer/devcontainer.json` & `.devcontainer/icon.svg` — Generic `universal:2` devcontainer referencing `python3 -m pip install -r requirements.txt` (although `requirements.txt` was removed in commit `ed1da78`)
  - `.gitignore` — Only ignores `notebooks/data`, `notebooks/cifar_net.pth`, `.ipynb_checkpoints/` (missing `.env`, `__pycache__/`, `.venv/`, `.pytest_cache/`, uploaded temp files)
  - `LICENSE` — Repository license file
  - `data/atlantis.csv`, `notebooks/*.ipynb` — Inherited template data/notebooks

### Local Runtime Status (Inspected on Windows)
- **Git**: `2.53.0.windows.3` (available)
- **Node.js / npm**: `v24.19.0` / `npm 11.17.0` (available)
- **Python**: Installing Python 3.12 via `winget` (`Python.Python.3.12`)
- **Docker**: Not installed in this environment (Docker configs will be authored and documented, and explicitly marked as not executed locally if Docker remains unavailable)
- **Tesseract OCR / Poppler**: Not installed in this environment (OCR pipeline will support Tesseract when present plus PyMuPDF + pure-Python fallback / graceful degradation)
- **Supabase Credentials**: Not configured yet (`.env` absent; `.env.example` and database migrations will be created cleanly without hardcoded credentials)

---

## 2. Existing Website & Feature Audit (`index.html`)

### Technology & Visual Identity
- **Frontend Stack**: HTML5, Tailwind CSS (CDN), FontAwesome 6.4.0 (CDN), Google Fonts (`Inter` + `Playfair Display`), Vanilla JavaScript.
- **Brand Palette**: Navy `#0B192C` (`brand-900`), `#1E3E62` (`brand-800`), Slate `#020617`–`#1E293B`, Gold `#D4AF37` (`brand-gold`).
- **Existing Layout**: Sticky header + SPA view switcher (`switchView(viewId)`) across 7 views.

### Feature-by-Feature Assessment

| Existing Module | Status | Observations & Gaps |
|---|---|---|
| **Home View (`home-view`)** | Works visually (Static) | Hero banner + 6 workspace cards. Missing About Us, Team, Services detail pages, Industries, Resources, Contact Us form, Privacy Policy, and Terms & Conditions. |
| **WhatsApp AI Assistant (`whatsapp-view`)** | Prototype only | Client-side keyword `if/else` replies (`processChatInput`), hardcoded placeholder `wa.me/919876543210`. No backend API, no document context, no audit trail. |
| **Client Portal (`portal-view`)** | Broken security / Mock | Generates OTP in browser memory and displays it directly on screen (`generatedCode` + hardcoded `"849201"` bypass). Displays hardcoded `"Acme Synthetics Private Limited"` data. No real auth, no RBAC, no session persistence. |
| **DSC Management (`dsc-view`)** | In-memory only | 3 hardcoded rows; newly added tokens vanish on page refresh. Also interpolates user input directly into `innerHTML` (XSS vulnerability). |
| **Client Document Portal (`docs-view`)** | Non-persistent stub | Drag-and-drop file picker only lists filename & KB size in DOM; nothing is uploaded or stored. Sample deliverable download triggers `alert(...)`. |
| **Tax Due Date Calendar (`calendar-view`)** | Static + local calc | 3 hardcoded cards (`GSTR-1`, `GSTR-3B`, `Advance Tax`), client-side filter, and local penalty/interest calculator (`₹50/day + 18% p.a.`). Not DB-backed or client-specific. |
| **Invoices & Billing (`billing-view`)** | Client-side preview only | Live preview calculates 9% CGST + 9% SGST = 18% and invokes `window.print()`. No DB persistence, no sequential invoice numbers, no PDF export API, no payment tracking. |

---

## 3. Company Information & Verification Status

The two reference links (`https://share.google/hyFrIZRQTNGSTT7CG`, `https://share.google/VxNt0B8LxrE4oP7VH`) could not be opened directly because `share.google` short links are not directly resolvable without manual user input.
- Existing `index.html` references:
  - Firm Name: **SSVS Associates** (*Chartered Accountants & Tax Consultants*)
  - Address in invoice template: *Jubilee Hills, Hyderabad - 500033*
  - Phone placeholder in WhatsApp link: `+91 9876543210`
- Public search also returned references to **SSVS & Associates** (`ssvsassociates.co.in`) with offices in Hyderabad and Vijayawada.
- **Policy Applied**: All firm contact details, office addresses, partner profiles, registration numbers, and confirmable service offerings are stored in configurable **System Settings** (editable by CEO/Super Admin) and `.env`/seed templates, clearly flagged for firm confirmation before production launch.

---

## 4. Key Architecture Gaps to Address

1. **Zero Backend & Zero Persistence**: Restore and build a full Python **FastAPI** backend with **Supabase PostgreSQL + Auth + Private Storage**, plus a local SQLite/filesystem fallback mode ONLY for isolated automated testing or pre-Supabase local verification while ensuring Supabase is the primary production architecture.
2. **Role-Based Access Control (RBAC)**: Implement all 6 required roles (`ceo_admin`, `chartered_accountant`, `ca_employee`, `article_assistant`, `individual_client`, `business_client`) enforced at FastAPI dependency level AND PostgreSQL Row Level Security (RLS) level.
3. **Complete Corporate Website**: Preserve the existing SSVS Associates navy/gold aesthetic and Vanilla JS architecture while expanding into a full 11-section public website + unified secure portal.
4. **Full Practice Management & CA Modules**: Clients, Employees, Departments, Tasks, Permanent Document Management (versioning, signed URLs, activity logs), Income Tax, GST, TDS, Audit, MCA/ROC, Payroll, Compliance Calendar, Billing & PDF Invoices, Client Communication, Notifications, Reports, and Local AI/OCR Document Assistance.
5. **Security Hardening**: Eliminate `innerHTML` XSS, enforce strict server-side JWT/session validation, validate MIME types/extensions/file sizes, isolate client data strictly, and never expose `SUPABASE_SERVICE_ROLE_KEY`.
