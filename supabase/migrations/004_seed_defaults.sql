-- =============================================================================
-- SSVS Associates CA Practice Management Platform
-- Migration 004: Default Roles, Permissions, Document Categories & Settings
-- =============================================================================

INSERT INTO public.roles (code, name, description, is_internal) VALUES
    ('ceo_admin', 'CEO / Super Administrator', 'Full firm governance, user & permission control, financial oversight, and audit logs.', true),
    ('chartered_accountant', 'Chartered Accountant', 'Assigned client management, tax/audit review, approvals, and client communication.', true),
    ('ca_employee', 'CA Employee', 'Task execution, document organization, working paper preparation, and compliance tracking.', true),
    ('article_assistant', 'Article Assistant / CA Student', 'Assisted working papers, document preparation, and assigned compliance tasks under supervision.', true),
    ('individual_client', 'Individual Client', 'Personal tax vault, document upload/download, compliance status, requests, and invoices.', false),
    ('business_client', 'Business / Corporate Client', 'Company profile, GST/TDS/Audit/MCA documents, compliance calendar, requests, and invoices.', false)
ON CONFLICT (code) DO NOTHING;

INSERT INTO public.permissions (code, module, description) VALUES
    ('firm:manage_settings', 'admin', 'Manage firm settings and public branding'),
    ('firm:view_audit_logs', 'admin', 'View system audit logs'),
    ('employees:manage', 'employees', 'Create, edit, activate/deactivate employees'),
    ('departments:manage', 'employees', 'Manage departments and team structure'),
    ('clients:create_edit', 'clients', 'Create and edit client profiles'),
    ('clients:assign', 'clients', 'Assign clients to CAs and employees'),
    ('documents:upload', 'documents', 'Upload documents for authorized clients'),
    ('documents:review', 'documents', 'Approve or reject submitted documents'),
    ('documents:delete', 'documents', 'Soft-delete authorized documents'),
    ('tasks:create_assign', 'tasks', 'Create and assign tasks'),
    ('tasks:review', 'tasks', 'Approve or reject completed tasks'),
    ('compliance:manage', 'compliance', 'Update statutory compliance records'),
    ('compliance:approve', 'compliance', 'Final professional review and approval'),
    ('billing:manage', 'billing', 'Create invoices and record payments'),
    ('reports:financial', 'reports', 'View firm revenue and financial analytics')
ON CONFLICT (code) DO NOTHING;

INSERT INTO public.document_categories (code, name, description, sort_order) VALUES
    ('pan', 'PAN', 'Permanent Account Number cards and verification records', 1),
    ('aadhaar', 'Aadhaar', 'Masked Aadhaar KYC documents', 2),
    ('gst_certificates', 'GST Certificates', 'GST registration certificates and amendments', 3),
    ('bank_statements', 'Bank Statements', 'Monthly/annual bank statements for reconciliation', 4),
    ('income_tax', 'Income Tax Documents', 'ITR acknowledgements, computations, AIS/TIS, 26AS', 5),
    ('form_16', 'Form 16', 'Form 16 / 16A TDS certificates', 6),
    ('tds_documents', 'TDS Documents', 'TDS challans, Form 24Q/26Q/27Q returns', 7),
    ('financial_statements', 'Financial Statements', 'Balance Sheet, Profit & Loss, Trial Balance', 8),
    ('audit_documents', 'Audit Documents', 'Audit working papers, 3CD/3CA/3CB reports, evidence', 9),
    ('invoices', 'Invoices', 'Tax invoices, credit/debit notes, expense bills', 10),
    ('company_registration', 'Company Registration Documents', 'COI, MOA, AOA, LLP Agreement, Partnership Deed', 11),
    ('mca_roc', 'MCA/ROC Documents', 'AOC-4, MGT-7, DIR-3 KYC, board resolutions', 12),
    ('agreements', 'Agreements', 'Engagement letters, contracts, lease & vendor agreements', 13),
    ('other', 'Other Documents', 'Miscellaneous supporting documents', 14)
ON CONFLICT (code) DO NOTHING;

INSERT INTO public.departments (code, name, description) VALUES
    ('DIRECT_TAX', 'Direct Taxation & ITR', 'Income tax advisory, computation, return preparation, and scrutiny support'),
    ('INDIRECT_TAX', 'GST & Indirect Tax', 'GST registrations, GSTR-1/3B filings, ITC reconciliation, and annual returns'),
    ('AUDIT_ASSURANCE', 'Audit & Assurance', 'Statutory audits, tax audits, internal audits, and risk reviews'),
    ('CORPORATE_ROC', 'MCA / ROC & Advisory', 'Incorporations, corporate secretarial filings, and business advisory')
ON CONFLICT (code) DO NOTHING;

INSERT INTO public.system_settings (key, value_json, description, is_public) VALUES
    (
        'firm_profile',
        '{
            "firm_name": "SSVS Associates",
            "tagline": "Chartered Accountants & Tax Advisory Suite",
            "verification_notice": "Placeholder firm contact details — confirm via CEO System Settings.",
            "head_office": "111, Aditya Trade Centre, Ameerpet, Hyderabad - 500038, Telangana (Confirm / Editable)",
            "branch_office": "Branch Office Address — Configurable in Admin Settings",
            "email": "contact@ssvsassociates.example.com",
            "phone": "+91 98765 43210",
            "whatsapp_number": "919876543210",
            "gstin": "36AABFS0000A1Z5",
            "icai_frn": "FRN-CONFIGURABLE",
            "office_hours": "Mon - Sat: 9:30 AM to 6:30 PM IST",
            "map_embed_note": "Map coordinates configurable in Admin Settings"
        }'::jsonb,
        'Editable corporate profile and contact details',
        true
    ),
    (
        'firm_services',
        '[
            {"slug": "income-tax", "name": "Income Tax Services", "confirmed": true, "category": "Direct Tax", "summary": "ITR preparation, tax computations, AIS/26AS reconciliation, and notice support."},
            {"slug": "gst-services", "name": "GST Services", "confirmed": true, "category": "Indirect Tax", "summary": "GST registration, GSTR-1 & GSTR-3B tracking, ITC reconciliation, and annual compliance."},
            {"slug": "tax-planning", "name": "Tax Planning", "confirmed": true, "category": "Direct Tax", "summary": "Structured personal and corporate tax optimization within statutory frameworks."},
            {"slug": "tax-auditing", "name": "Tax Auditing", "confirmed": true, "category": "Audit", "summary": "Section 44AB tax audit preparation, working papers, and Form 3CD review."},
            {"slug": "internal-auditing", "name": "Internal Auditing", "confirmed": true, "category": "Audit", "summary": "Internal control testing, process risk reviews, and management audit reports."},
            {"slug": "statutory-auditing", "name": "Statutory Auditing", "confirmed": true, "category": "Audit", "summary": "Companies Act statutory audit support, schedules, and financial statement verification."},
            {"slug": "accounting-bookkeeping", "name": "Accounting & Bookkeeping", "confirmed": true, "category": "Accounting", "summary": "Monthly books maintenance, ledger scrutiny, and MIS financial reporting."},
            {"slug": "tds-compliance", "name": "TDS Compliance", "confirmed": true, "category": "Direct Tax", "summary": "Challan tracking, Form 24Q/26Q/27Q preparation, and Form 16/16A management."},
            {"slug": "payroll-services", "name": "Payroll Services", "confirmed": false, "category": "Configurable", "summary": "Salary structuring, PF/ESI/TDS computation tracking, and payslip workflow (configurable offering)."},
            {"slug": "company-registration", "name": "Company Registration", "confirmed": true, "category": "Corporate", "summary": "Private Limited, LLP, OPC, and Partnership incorporation documentation."},
            {"slug": "mca-roc-compliance", "name": "MCA & ROC Compliance", "confirmed": true, "category": "Corporate", "summary": "Annual AOC-4, MGT-7, DIR-3 KYC, and statutory register tracking."},
            {"slug": "business-advisory", "name": "Business Advisory", "confirmed": false, "category": "Configurable", "summary": "Entity structuring, project reports, and financial feasibility studies (configurable offering)."},
            {"slug": "financial-consulting", "name": "Financial Consulting", "confirmed": false, "category": "Configurable", "summary": "Cash flow forecasting, budgeting, and CFO advisory support (configurable offering)."},
            {"slug": "compliance-management", "name": "Compliance Management", "confirmed": true, "category": "Governance", "summary": "Unified multi-entity compliance calendar, DSC custody, and deadline governance."}
        ]'::jsonb,
        'Service catalog with confirmed vs configurable indicator',
        true
    )
ON CONFLICT (key) DO NOTHING;
