"""Employee, department, designation, and staff activity management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import INTERNAL_ROLES, get_client_ip, require_roles
from ..models.system import ActivityLog
from ..models.user import Department, Employee, LocalCredential, Profile
from ..schemas.common import DepartmentCreate, EmployeeCreate, EmployeeUpdate
from ..services.audit_service import record_activity
from ..services.security import hash_password

router = APIRouter(prefix="/api/employees", tags=["Employees & Departments"])


def _serialize_employee(emp: Employee) -> dict:
    return {
        "id": emp.id,
        "profile_id": emp.profile_id,
        "employee_code": emp.employee_code,
        "full_name": emp.profile.full_name,
        "email": emp.profile.email,
        "phone": emp.profile.phone,
        "role_code": emp.profile.role_code,
        "department_id": emp.department_id,
        "department_name": emp.department.name if emp.department else None,
        "designation": emp.designation,
        "icai_membership_no": emp.icai_membership_no,
        "joining_date": emp.joining_date.isoformat() if emp.joining_date else None,
        "leave_balance_days": float(emp.leave_balance_days),
        "is_active": emp.is_active and emp.profile.is_active,
        "created_at": emp.created_at.isoformat(),
    }


@router.get("/departments/list")
def list_departments(
    _: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    """List firm departments."""
    depts = db.query(Department).order_by(Department.name.asc()).all()
    return [
        {
            "id": d.id,
            "code": d.code,
            "name": d.name,
            "description": d.description,
            "is_active": d.is_active,
        }
        for d in depts
    ]


@router.post("/departments", status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin")),
    db: Session = Depends(get_db),
):
    """Create a department (CEO only)."""
    code = payload.code.strip().upper()
    if db.query(Department).filter((Department.code == code) | (Department.name == payload.name.strip())).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department already exists.")

    dept = Department(code=code, name=payload.name.strip(), description=payload.description)
    db.add(dept)
    db.flush()
    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="department.created",
        entity_type="department",
        entity_id=dept.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"id": dept.id, "code": dept.code, "name": dept.name, "description": dept.description}


@router.get("")
def list_employees(
    _: Profile = Depends(require_roles(*INTERNAL_ROLES)),
    db: Session = Depends(get_db),
):
    """List firm employees (internal staff only)."""
    rows = db.query(Employee).join(Profile).order_by(Profile.full_name.asc()).all()
    return [_serialize_employee(e) for e in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin")),
    db: Session = Depends(get_db),
):
    """Register a new CA/employee/article assistant account (CEO only)."""
    email = payload.email.strip().lower()
    if db.query(Profile).filter(Profile.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")
    if db.query(Employee).filter(Employee.employee_code == payload.employee_code.strip().upper()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Employee code already exists.")

    profile = Profile(
        email=email,
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        role_code=payload.role_code,
        is_active=True,
    )
    db.add(profile)
    db.flush()

    db.add(LocalCredential(profile_id=profile.id, password_hash=hash_password(payload.password)))

    emp = Employee(
        profile_id=profile.id,
        employee_code=payload.employee_code.strip().upper(),
        department_id=payload.department_id or None,
        designation=payload.designation.strip(),
        icai_membership_no=payload.icai_membership_no,
        joining_date=payload.joining_date,
        leave_balance_days=payload.leave_balance_days,
        is_active=True,
    )
    db.add(emp)
    db.flush()

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="employee.created",
        entity_type="employee",
        entity_id=emp.id,
        details={"employee_code": emp.employee_code, "role_code": profile.role_code},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(emp)
    return _serialize_employee(emp)


@router.patch("/{employee_id}")
def update_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    request: Request,
    current_user: Profile = Depends(require_roles("ceo_admin")),
    db: Session = Depends(get_db),
):
    """Update employee profile, department, role, or activation state (CEO only)."""
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")

    if payload.full_name is not None:
        emp.profile.full_name = payload.full_name.strip()
    if payload.phone is not None:
        emp.profile.phone = payload.phone
    if payload.role_code is not None:
        emp.profile.role_code = payload.role_code
    if payload.department_id is not None:
        emp.department_id = payload.department_id or None
    if payload.designation is not None:
        emp.designation = payload.designation.strip()
    if payload.icai_membership_no is not None:
        emp.icai_membership_no = payload.icai_membership_no
    if payload.leave_balance_days is not None:
        emp.leave_balance_days = payload.leave_balance_days
    if payload.is_active is not None:
        emp.is_active = payload.is_active
        emp.profile.is_active = payload.is_active

    record_activity(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role_code,
        action="employee.updated",
        entity_type="employee",
        entity_id=emp.id,
        details={"is_active": emp.is_active, "role_code": emp.profile.role_code},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(emp)
    return _serialize_employee(emp)


@router.get("/{employee_id}/activity")
def get_employee_activity(
    employee_id: str,
    current_user: Profile = Depends(require_roles("ceo_admin", "chartered_accountant")),
    db: Session = Depends(get_db),
):
    """Return activity logs for a specific employee."""
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")
    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.actor_id == emp.profile_id)
        .order_by(ActivityLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details_json,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
