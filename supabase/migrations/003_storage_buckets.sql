-- =============================================================================
-- SSVS Associates CA Practice Management Platform
-- Migration 003: Private Supabase Storage Buckets & Object RLS Policies
-- =============================================================================

-- Private bucket for confidential client documents (NEVER public)
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'client-documents',
    'client-documents',
    false,
    26214400, -- 25 MB limit
    ARRAY[
        'application/pdf',
        'image/png',
        'image/jpeg',
        'image/webp',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'application/vnd.ms-excel',
        'text/csv',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/zip'
    ]
)
ON CONFLICT (id) DO UPDATE SET
    public = false,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;

-- Private bucket for generated PDF invoices
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'firm-invoices',
    'firm-invoices',
    false,
    10485760,
    ARRAY['application/pdf']
)
ON CONFLICT (id) DO UPDATE SET
    public = false,
    file_size_limit = EXCLUDED.file_size_limit;

-- Storage objects RLS: folder prefix is <client_id>/<document_id>/...
DROP POLICY IF EXISTS storage_client_docs_select ON storage.objects;
CREATE POLICY storage_client_docs_select ON storage.objects
    FOR SELECT TO authenticated
    USING (
        bucket_id = 'client-documents'
        AND public.can_access_client((storage.foldername(name))[1]::uuid)
    );

DROP POLICY IF EXISTS storage_client_docs_insert ON storage.objects;
CREATE POLICY storage_client_docs_insert ON storage.objects
    FOR INSERT TO authenticated
    WITH CHECK (
        bucket_id = 'client-documents'
        AND public.can_access_client((storage.foldername(name))[1]::uuid)
    );

DROP POLICY IF EXISTS storage_client_docs_delete ON storage.objects;
CREATE POLICY storage_client_docs_delete ON storage.objects
    FOR DELETE TO authenticated
    USING (
        bucket_id = 'client-documents'
        AND public.current_role_code() IN ('ceo_admin', 'chartered_accountant')
    );
