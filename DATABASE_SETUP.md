# Database & Supabase Setup Guide

## Architecture
- **Production Database**: Supabase PostgreSQL
- **Local / Test Database**: SQLite (`sqlite:///./backend/ssvs_local.db`) using the identical SQLAlchemy 2.0 ORM models in `backend/app/models/`.
- **Private File Storage**: Supabase Storage private buckets (`client-documents` and `firm-invoices`) — never store document binaries in PostgreSQL and never make client buckets public.

## SQL Migration Files (`supabase/migrations/`)

Run these SQL scripts in order inside the **Supabase SQL Editor** (or via Supabase CLI `supabase db push`):

1. `supabase/migrations/001_initial_schema.sql`
   Creates normalized tables (`roles`, `permissions`, `role_permissions`, `profiles`, `departments`, `employees`, `clients`, `companies`, `client_contacts`, `client_assignments`, `document_categories`, `documents`, `document_versions`, `tasks`, `task_comments`, `compliance_deadlines`, `compliance_records`, `tax_records`, `audit_records`, `payroll_records`, `dsc_tokens`, `invoices`, `invoice_items`, `payments`, `client_requests`, `messages`, `notifications`, `activity_logs`, `system_settings`, `contact_inquiries`), indexes, and `updated_at` triggers.
2. `supabase/migrations/002_rls_policies.sql`
   Enables Row Level Security across all tables and defines `current_role_code()`, `is_internal_staff()`, `is_ceo_or_ca()`, and `can_access_client(target_client_id)` helper functions.
3. `supabase/migrations/003_storage_buckets.sql`
   Creates private buckets `client-documents` (25 MB limit, MIME allowlist) and `firm-invoices` (10 MB limit) plus `storage.objects` RLS policies keyed by `<client_id>/<document_id>/...`.
4. `supabase/migrations/004_seed_defaults.sql`
   Seeds the 6 roles, permissions, 14 document categories, 4 departments, and editable `firm_profile` / `firm_services` settings.

## Connecting the Backend to Supabase
Update `.env`:
```env
DATABASE_URL=postgresql+psycopg://postgres:<DB_PASSWORD>@db.<PROJECT_REF>.supabase.co:5432/postgres?sslmode=require
SUPABASE_URL=https://<PROJECT_REF>.supabase.co
SUPABASE_ANON_KEY=<SUPABASE_ANON_KEY>
SUPABASE_SERVICE_ROLE_KEY=<SUPABASE_SERVICE_ROLE_KEY>
SUPABASE_JWT_SECRET=<SUPABASE_JWT_SECRET>
```
> **Security Note**: `SUPABASE_SERVICE_ROLE_KEY` must ONLY exist on the backend server environment and must never be sent to browsers.
