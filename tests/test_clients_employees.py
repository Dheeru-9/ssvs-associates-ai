"""Employee management, activation/deactivation, client creation, and assignment tests."""

from .conftest import auth_headers


def test_ceo_employee_and_client_assignment_journey(client):
    ceo_hdrs = auth_headers(client, "ceo@ssvs-demo.com", "SsvsAdmin@2026")

    # Create employee
    emp_res = client.post(
        "/api/employees",
        headers=ceo_hdrs,
        json={
            "email": "newstaff@ssvs-demo.com",
            "full_name": "Priya Nair",
            "password": "StaffPass@2026",
            "role_code": "ca_employee",
            "employee_code": "SSVS-EMP-099",
            "designation": "Audit Senior",
        },
    )
    assert emp_res.status_code == 201, emp_res.text
    emp_id = emp_res.json()["id"]

    # New employee initially sees 0 unassigned clients
    new_emp_hdrs = auth_headers(client, "newstaff@ssvs-demo.com", "StaffPass@2026")
    assert client.get("/api/clients", headers=new_emp_hdrs).json() == []

    # CEO creates a new business client and assigns new employee
    cl_res = client.post(
        "/api/clients",
        headers=ceo_hdrs,
        json={
            "client_code": "SSVS-CORP-901",
            "client_type": "business",
            "display_name": "Deccan Precision Engineering Pvt Ltd",
            "gstin": "36AAACD9011F1Z1",
            "pan": "AAACD9011F",
            "category": "Manufacturing",
        },
    )
    assert cl_res.status_code == 201, cl_res.text
    cl_id = cl_res.json()["id"]

    # Unassigned employee still blocked
    assert client.get(f"/api/clients/{cl_id}", headers=new_emp_hdrs).status_code == 403

    # Assign employee
    asgn_res = client.post(
        f"/api/clients/{cl_id}/assignments",
        headers=ceo_hdrs,
        json={"employee_id": emp_id, "assignment_role": "staff"},
    )
    assert asgn_res.status_code == 201
    assert client.get(f"/api/clients/{cl_id}", headers=new_emp_hdrs).status_code == 200

    # Deactivate employee -> immediate API denial
    deact = client.patch(f"/api/employees/{emp_id}", headers=ceo_hdrs, json={"is_active": False})
    assert deact.status_code == 200
    assert client.get("/api/clients", headers=new_emp_hdrs).status_code == 401
