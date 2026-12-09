"""Authentication, 6-role RBAC, and strict client-isolation FastAPI dependencies."""

from typing import Callable, Iterable, List, Optional, Set

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_
from sqlalchemy.orm import Session

from .database import get_db
from .models.client import Client, ClientAssignment, ClientContact
from .models.user import Employee, Profile
from .services.security import decode_access_token

INTERNAL_ROLES: Set[str] = {
    "ceo_admin",
    "chartered_accountant",
    "ca_employee",
    "article_assistant",
}
CLIENT_ROLES: Set[str] = {"individual_client", "business_client"}
ALL_ROLES: Set[str] = INTERNAL_ROLES | CLIENT_ROLES

bearer_scheme = HTTPBearer(auto_error=False)


def get_client_ip(request: Request) -> str:
    """Extract client IP safely for audit logging."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Profile:
    """Authenticate Bearer JWT and load active user profile from the database."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required.",
        )

    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject claim.",
        )

    profile = db.query(Profile).filter(Profile.id == str(user_id)).first()
    if not profile or not profile.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or not found.",
        )

    if profile.role_code in INTERNAL_ROLES:
        emp = db.query(Employee).filter(Employee.profile_id == profile.id).first()
        if emp and not emp.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Employee account has been deactivated.",
            )

    return profile


def require_roles(*allowed_roles: str) -> Callable[[Profile], Profile]:
    """Return a dependency enforcing that the authenticated user holds an allowed role."""
    allowed: Iterable[str] = set(allowed_roles)

    def _checker(current_user: Profile = Depends(get_current_user)) -> Profile:
        if current_user.role_code not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return current_user

    return _checker


def get_employee_for_user(db: Session, user: Profile) -> Optional[Employee]:
    """Return Employee record linked to an internal staff user, if any."""
    if user.role_code not in INTERNAL_ROLES:
        return None
    return db.query(Employee).filter(Employee.profile_id == user.id).first()


def get_accessible_client_ids(db: Session, user: Profile) -> Optional[List[str]]:
    """
    Return list of client IDs the user is authorized to access.
    Returns None for ceo_admin (unrestricted firm-wide access).
    """
    if user.role_code == "ceo_admin":
        return None

    if user.role_code in INTERNAL_ROLES:
        emp = get_employee_for_user(db, user)
        if not emp or not emp.is_active:
            return []
        assigned_via_table = (
            db.query(ClientAssignment.client_id)
            .filter(ClientAssignment.employee_id == emp.id, ClientAssignment.is_active.is_(True))
            .all()
        )
        assigned_as_lead = db.query(Client.id).filter(Client.assigned_ca_id == emp.id).all()
        ids = {row[0] for row in assigned_via_table} | {row[0] for row in assigned_as_lead}
        return sorted(ids)

    # Strict client isolation for individual_client & business_client
    direct_clients = db.query(Client.id).filter(Client.primary_profile_id == user.id).all()
    contact_clients = (
        db.query(ClientContact.client_id).filter(ClientContact.profile_id == user.id).all()
    )
    ids = {row[0] for row in direct_clients} | {row[0] for row in contact_clients}
    return sorted(ids)


def assert_client_access(db: Session, user: Profile, client_id: str) -> Client:
    """Verify client exists and current user is authorized to access its records."""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")

    accessible = get_accessible_client_ids(db, user)
    if accessible is not None and client_id not in accessible:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you are not authorized to access this client's records.",
        )
    return client


def is_internal_user(user: Profile) -> bool:
    """Return True if user belongs to firm staff."""
    return user.role_code in INTERNAL_ROLES


def scope_query_to_clients(query, client_column, db: Session, user: Profile):
    """Filter a SQLAlchemy query to only clients accessible by the current user."""
    accessible = get_accessible_client_ids(db, user)
    if accessible is None:
        return query
    if not accessible:
        return query.filter(or_(client_column == "__NO_ACCESS__"))
    return query.filter(client_column.in_(accessible))
