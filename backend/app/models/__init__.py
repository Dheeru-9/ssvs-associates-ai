"""SQLAlchemy ORM models matching the SSVS Associates PostgreSQL schema."""

from .billing import Invoice, InvoiceItem, Payment
from .client import Client, ClientAssignment, ClientContact, Company
from .communication import ClientRequest, Message, Notification
from .compliance import (
    AuditRecord,
    ComplianceDeadline,
    ComplianceRecord,
    DSCToken,
    PayrollRecord,
    TaxRecord,
)
from .document import Document, DocumentCategory, DocumentVersion
from .system import ActivityLog, ContactInquiry, SystemSetting
from .task import Task, TaskComment
from .user import Department, Employee, LocalCredential, Permission, Profile, Role, RolePermission

__all__ = [
    "Role",
    "Permission",
    "RolePermission",
    "Profile",
    "LocalCredential",
    "Department",
    "Employee",
    "Client",
    "Company",
    "ClientContact",
    "ClientAssignment",
    "DocumentCategory",
    "Document",
    "DocumentVersion",
    "Task",
    "TaskComment",
    "ComplianceDeadline",
    "ComplianceRecord",
    "TaxRecord",
    "AuditRecord",
    "PayrollRecord",
    "DSCToken",
    "Invoice",
    "InvoiceItem",
    "Payment",
    "ClientRequest",
    "Message",
    "Notification",
    "ActivityLog",
    "SystemSetting",
    "ContactInquiry",
]
