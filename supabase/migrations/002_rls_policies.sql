-- =============================================================================
-- SSVS Associates CA Practice Management Platform
-- Migration 002: Row Level Security (RLS) Policies & Access Helper Functions
-- =============================================================================

CREATE OR REPLACE FUNCTION public.current_role_code()
RETURNS TEXT AS $$
    SELECT role_code FROM public.profiles WHERE id = auth.uid() AND is_active = true;
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION public.is_internal_staff()
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.profiles
        WHERE id = auth.uid()
          AND is_active = true
          AND role_code IN ('ceo_admin', 'chartered_accountant', 'ca_employee', 'article_assistant')
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION public.is_ceo_or_ca()
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.profiles
        WHERE id = auth.uid()
          AND is_active = true
          AND role_code IN ('ceo_admin', 'chartered_accountant')
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION public.can_access_client(target_client_id UUID)
RETURNS BOOLEAN AS $$
DECLARE
    v_role TEXT;
BEGIN
    SELECT role_code INTO v_role FROM public.profiles WHERE id = auth.uid() AND is_active = true;
    IF v_role IS NULL THEN
        RETURN false;
    END IF;
    IF v_role = 'ceo_admin' THEN
        RETURN true;
    END IF;
    IF v_role IN ('chartered_accountant', 'ca_employee', 'article_assistant') THEN
        RETURN EXISTS (
            SELECT 1
            FROM public.employees e
            LEFT JOIN public.client_assignments ca ON ca.employee_id = e.id AND ca.is_active = true
            LEFT JOIN public.clients c ON c.assigned_ca_id = e.id
            WHERE e.profile_id = auth.uid()
              AND e.is_active = true
              AND (ca.client_id = target_client_id OR c.id = target_client_id)
        );
    END IF;
    -- Client roles: strict isolation to their own client record or authorized contact link
    RETURN EXISTS (
        SELECT 1 FROM public.clients c
        WHERE c.id = target_client_id
          AND (
              c.primary_profile_id = auth.uid()
              OR EXISTS (
                  SELECT 1 FROM public.client_contacts cc
                  WHERE cc.client_id = c.id AND cc.profile_id = auth.uid()
              )
          )
    );
END;
$$ LANGUAGE plpgsql STABLE SECURITY DEFINER;

-- Enable RLS across all sensitive tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.departments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.client_contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.client_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.task_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.compliance_deadlines ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.compliance_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tax_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.payroll_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dsc_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.invoice_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.client_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.activity_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.system_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.contact_inquiries ENABLE ROW LEVEL SECURITY;

-- Profiles
DROP POLICY IF EXISTS profiles_select ON public.profiles;
CREATE POLICY profiles_select ON public.profiles
    FOR SELECT USING (id = auth.uid() OR public.current_role_code() = 'ceo_admin' OR public.is_internal_staff());

DROP POLICY IF EXISTS profiles_update_self ON public.profiles;
CREATE POLICY profiles_update_self ON public.profiles
    FOR UPDATE USING (id = auth.uid() OR public.current_role_code() = 'ceo_admin');

-- Departments & Employees (internal staff only; writes restricted to CEO)
DROP POLICY IF EXISTS departments_read ON public.departments;
CREATE POLICY departments_read ON public.departments FOR SELECT USING (public.is_internal_staff());
DROP POLICY IF EXISTS departments_write ON public.departments;
CREATE POLICY departments_write ON public.departments FOR ALL USING (public.current_role_code() = 'ceo_admin');

DROP POLICY IF EXISTS employees_read ON public.employees;
CREATE POLICY employees_read ON public.employees
    FOR SELECT USING (profile_id = auth.uid() OR public.is_internal_staff());
DROP POLICY IF EXISTS employees_write ON public.employees;
CREATE POLICY employees_write ON public.employees
    FOR ALL USING (public.current_role_code() = 'ceo_admin');

-- Clients, Companies, Contacts, Assignments
DROP POLICY IF EXISTS clients_access ON public.clients;
CREATE POLICY clients_access ON public.clients
    FOR SELECT USING (public.can_access_client(id));
DROP POLICY IF EXISTS clients_write ON public.clients;
CREATE POLICY clients_write ON public.clients
    FOR ALL USING (public.is_ceo_or_ca());

DROP POLICY IF EXISTS companies_access ON public.companies;
CREATE POLICY companies_access ON public.companies
    FOR SELECT USING (public.can_access_client(client_id));
DROP POLICY IF EXISTS companies_write ON public.companies;
CREATE POLICY companies_write ON public.companies
    FOR ALL USING (public.is_ceo_or_ca());

DROP POLICY IF EXISTS contacts_access ON public.client_contacts;
CREATE POLICY contacts_access ON public.client_contacts
    FOR SELECT USING (public.can_access_client(client_id));

DROP POLICY IF EXISTS assignments_access ON public.client_assignments;
CREATE POLICY assignments_access ON public.client_assignments
    FOR SELECT USING (public.can_access_client(client_id));
DROP POLICY IF EXISTS assignments_write ON public.client_assignments;
CREATE POLICY assignments_write ON public.client_assignments
    FOR ALL USING (public.current_role_code() = 'ceo_admin');

-- Documents & Versions (strict client isolation + hidden internal-only docs for clients)
DROP POLICY IF EXISTS documents_select ON public.documents;
CREATE POLICY documents_select ON public.documents
    FOR SELECT USING (
        is_deleted = false
        AND public.can_access_client(client_id)
        AND (public.is_internal_staff() OR is_client_visible = true)
    );
DROP POLICY IF EXISTS documents_insert ON public.documents;
CREATE POLICY documents_insert ON public.documents
    FOR INSERT WITH CHECK (public.can_access_client(client_id) AND uploaded_by = auth.uid());
DROP POLICY IF EXISTS documents_update ON public.documents;
CREATE POLICY documents_update ON public.documents
    FOR UPDATE USING (public.can_access_client(client_id) AND public.is_internal_staff());

DROP POLICY IF EXISTS document_versions_select ON public.document_versions;
CREATE POLICY document_versions_select ON public.document_versions
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = document_id
              AND d.is_deleted = false
              AND public.can_access_client(d.client_id)
              AND (public.is_internal_staff() OR d.is_client_visible = true)
        )
    );

-- Tasks & Comments
DROP POLICY IF EXISTS tasks_select ON public.tasks;
CREATE POLICY tasks_select ON public.tasks
    FOR SELECT USING (
        (client_id IS NOT NULL AND public.can_access_client(client_id))
        OR (client_id IS NULL AND public.is_internal_staff())
    );
DROP POLICY IF EXISTS tasks_write ON public.tasks;
CREATE POLICY tasks_write ON public.tasks
    FOR ALL USING (public.is_internal_staff());

DROP POLICY IF EXISTS task_comments_select ON public.task_comments;
CREATE POLICY task_comments_select ON public.task_comments
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.tasks t
            WHERE t.id = task_id
              AND ((t.client_id IS NOT NULL AND public.can_access_client(t.client_id)) OR public.is_internal_staff())
        )
        AND (public.is_internal_staff() OR is_internal = false)
    );

-- Compliance, Tax, Audit, Payroll, DSC
DROP POLICY IF EXISTS deadlines_select ON public.compliance_deadlines;
CREATE POLICY deadlines_select ON public.compliance_deadlines
    FOR SELECT USING (
        is_statutory_template = true
        OR (client_id IS NOT NULL AND public.can_access_client(client_id))
        OR (client_id IS NULL AND public.is_internal_staff())
    );

DROP POLICY IF EXISTS compliance_records_select ON public.compliance_records;
CREATE POLICY compliance_records_select ON public.compliance_records
    FOR SELECT USING (public.can_access_client(client_id));

DROP POLICY IF EXISTS tax_records_select ON public.tax_records;
CREATE POLICY tax_records_select ON public.tax_records
    FOR SELECT USING (public.can_access_client(client_id));

DROP POLICY IF EXISTS audit_records_select ON public.audit_records;
CREATE POLICY audit_records_select ON public.audit_records
    FOR SELECT USING (public.can_access_client(client_id));

DROP POLICY IF EXISTS payroll_records_select ON public.payroll_records;
CREATE POLICY payroll_records_select ON public.payroll_records
    FOR SELECT USING (
        public.current_role_code() IN ('ceo_admin', 'chartered_accountant', 'business_client')
        AND public.can_access_client(client_id)
    );

DROP POLICY IF EXISTS dsc_tokens_select ON public.dsc_tokens;
CREATE POLICY dsc_tokens_select ON public.dsc_tokens
    FOR SELECT USING (
        public.is_internal_staff()
        OR (client_id IS NOT NULL AND public.can_access_client(client_id))
    );

-- Billing, Invoices, Payments
DROP POLICY IF EXISTS invoices_select ON public.invoices;
CREATE POLICY invoices_select ON public.invoices
    FOR SELECT USING (
        public.current_role_code() IN ('ceo_admin', 'chartered_accountant', 'individual_client', 'business_client')
        AND public.can_access_client(client_id)
    );
DROP POLICY IF EXISTS invoice_items_select ON public.invoice_items;
CREATE POLICY invoice_items_select ON public.invoice_items
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM public.invoices i WHERE i.id = invoice_id AND public.can_access_client(i.client_id))
    );
DROP POLICY IF EXISTS payments_select ON public.payments;
CREATE POLICY payments_select ON public.payments
    FOR SELECT USING (public.can_access_client(client_id));

-- Client Requests & Messages (Clients never see is_internal_note = true)
DROP POLICY IF EXISTS client_requests_access ON public.client_requests;
CREATE POLICY client_requests_access ON public.client_requests
    FOR SELECT USING (public.can_access_client(client_id));

DROP POLICY IF EXISTS messages_select ON public.messages;
CREATE POLICY messages_select ON public.messages
    FOR SELECT USING (
        public.can_access_client(client_id)
        AND (public.is_internal_staff() OR is_internal_note = false)
    );

-- Notifications, Audit Logs, System Settings, Contact Inquiries
DROP POLICY IF EXISTS notifications_own ON public.notifications;
CREATE POLICY notifications_own ON public.notifications
    FOR ALL USING (recipient_id = auth.uid());

DROP POLICY IF EXISTS activity_logs_ceo ON public.activity_logs;
CREATE POLICY activity_logs_ceo ON public.activity_logs
    FOR SELECT USING (public.current_role_code() = 'ceo_admin');

DROP POLICY IF EXISTS system_settings_read ON public.system_settings;
CREATE POLICY system_settings_read ON public.system_settings
    FOR SELECT USING (is_public = true OR public.is_internal_staff());
DROP POLICY IF EXISTS system_settings_write ON public.system_settings;
CREATE POLICY system_settings_write ON public.system_settings
    FOR ALL USING (public.current_role_code() = 'ceo_admin');

DROP POLICY IF EXISTS contact_inquiries_insert ON public.contact_inquiries;
CREATE POLICY contact_inquiries_insert ON public.contact_inquiries
    FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS contact_inquiries_read ON public.contact_inquiries;
CREATE POLICY contact_inquiries_read ON public.contact_inquiries
    FOR SELECT USING (public.is_ceo_or_ca());
