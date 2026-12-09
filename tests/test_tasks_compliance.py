"""Task workflow, CA approval, compliance modules, DSC tokens, and deadlines tests."""

from datetime import date, timedelta

from .conftest import auth_headers


def test_task_review_workflow_and_compliance_modules(client):
    emp_hdrs = auth_headers(client, "employee@ssvs-demo.com", "SsvsStaff@2026")
    ca_hdrs = auth_headers(client, "ca@ssvs-demo.com", "SsvsCa@2026")

    clients = client.get("/api/clients", headers=ca_hdrs).json()
    biz_id = next(c["id"] for c in clients if c["client_type"] == "business")

    # Create task
    t_res = client.post(
        "/api/tasks",
        headers=ca_hdrs,
        json={"client_id": biz_id, "title": "Prepare TDS Q3 Return", "priority": "high"},
    )
    assert t_res.status_code == 201
    task_id = t_res.json()["id"]

    # Employee submits for review, cannot self-complete
    assert client.patch(f"/api/tasks/{task_id}", headers=emp_hdrs, json={"status": "pending_review"}).status_code == 200
    assert client.patch(f"/api/tasks/{task_id}", headers=emp_hdrs, json={"status": "completed"}).status_code == 403

    # CA approves completion
    done = client.patch(f"/api/tasks/{task_id}", headers=ca_hdrs, json={"status": "completed"})
    assert done.status_code == 200
    assert done.json()["status"] == "completed"

    # DSC token creation persists
    dsc = client.post(
        "/api/compliance/dsc",
        headers=emp_hdrs,
        json={
            "client_id": biz_id,
            "holder_name": "Director Test",
            "entity_name": "Acme Synthetics Private Limited",
            "token_serial": "HYD-TEST-5501",
            "safe_location": "Cabinet C, Drawer 1",
            "expiry_date": (date.today() + timedelta(days=90)).isoformat(),
        },
    )
    assert dsc.status_code == 201
    assert any(t["token_serial"] == "HYD-TEST-5501" for t in client.get("/api/compliance/dsc", headers=ca_hdrs).json())

    # Compliance record creation & CA approval
    comp = client.post(
        "/api/compliance/records",
        headers=emp_hdrs,
        json={
            "client_id": biz_id,
            "module": "tds",
            "period_label": "Q3 FY26-27",
            "assessment_or_fy": "FY 2026-27",
            "status": "pending_review",
        },
    )
    assert comp.status_code == 201
    comp_id = comp.json()["id"]
    assert client.patch(f"/api/compliance/records/{comp_id}", headers=emp_hdrs, json={"status": "filed"}).status_code == 403
    assert client.patch(f"/api/compliance/records/{comp_id}", headers=ca_hdrs, json={"status": "approved"}).status_code == 200
