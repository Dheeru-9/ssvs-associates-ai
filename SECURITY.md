# Security Architecture & Controls — SSVS Associates

## 1. Authentication & Token Verification
- All authenticated endpoints require `Authorization: Bearer <JWT>`.
- Passwords stored locally use **PBKDF2-HMAC-SHA256** (310,000 iterations, random 16-byte salt, constant-time verification via `hmac.compare_digest`).
- In Supabase mode, authentication integrates with Supabase Auth and verifies JWT signatures against `SUPABASE_JWT_SECRET`.
- The backend **never** trusts role names, user IDs, or client IDs sent by the browser; every request reloads the active `Profile` and `Employee` state from the database.

## 2. Role-Based Access Control (6 Roles)
| Role | Clients Scope | Employees/Settings | Documents | Tasks & Compliance | Billing | Audit Logs |
|---|---|---|---|---|---|---|
| `ceo_admin` | All clients | Full CRUD + Deactivate | Full + Review + Delete | Full + Approve | Full + Record Payment | Full Access |
| `chartered_accountant` | Assigned clients | Read directory | Upload + Review + Delete | Create + Approve | Create + Record Payment | Denied (`403`) |
| `ca_employee` | Assigned clients | Read directory | Upload + Rename | Create + Submit Review | Denied (`403`) | Denied (`403`) |
| `article_assistant` | Assigned clients | Read directory | Upload (No delete) | Update + Submit Review | Denied (`403`) | Denied (`403`) |
| `individual_client` | Own record only | Denied (`403`) | Own visible docs only | View own | View/PDF own invoices | Denied (`403`) |
| `business_client` | Own company only | Denied (`403`) | Own visible docs only | View own | View/PDF own invoices | Denied (`403`) |

## 3. Client Isolation & Private Document Storage
- `assert_client_access()` and `get_accessible_client_ids()` enforce strict client boundaries on every endpoint.
- PostgreSQL Row Level Security (`002_rls_policies.sql`) and Storage RLS (`003_storage_buckets.sql`) mirror the exact same rules at the database layer.
- Uploaded files undergo extension allowlisting, MIME validation, filename sanitization (`sanitize_filename`), size limits (25 MB), and magic-byte header verification (PDF/PNG/JPEG/Office OpenXML/ZIP).
- Downloads use short-lived signed URLs (`SIGNED_URL_TTL_SECONDS=300`) and `X-Content-Type-Options: nosniff`.
- Internal firm notes (`is_internal_note = true`) and internal-only documents (`is_client_visible = false`) are filtered out for client accounts.

## 4. XSS & HTTP Hardening
- Frontend renders all dynamic text via `escapeHtml()` — eliminating unsafe `innerHTML` script injection.
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`) are added on all responses.
- Public Contact Us includes server-side Pydantic validation and honeypot spam detection.
