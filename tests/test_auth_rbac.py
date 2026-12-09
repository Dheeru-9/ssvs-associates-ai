"""Authentication, 6-role RBAC, and strict client data isolation tests."""

from .conftest import auth_headers


def test_unauthenticated_requests_rejected(client):
    for path in ("/api/dashboard/overview", "/api/clients", "/api/documents", "/api/admin/audit-logs"):
        res = client.get(path)
        assert res.status_code == 401


def test_all_six_roles_login_and_dashboard_scoping(client):
    accounts = [
        ("ceo@ssvs-demo.com", "SsvsAdmin@2026", "ceo_admin"),
        ("ca@ssvs-demo.com", "SsvsCa@2026", "chartered_accountant"),
        ("employee@ssvs-demo.com", "SsvsStaff@2026", "ca_employee"),
        ("article@ssvs-demo.com", "SsvsArticle@2026", "article_assistant"),
        ("individual@ssvs-demo.com", "SsvsClient@2026", "individual_client"),
        ("business@ssvs-demo.com", "SsvsBiz@2026", "business_client"),
    ]
    for email, pwd, expected_role in accounts:
        hdrs = auth_headers(client, email, pwd)
        me = client.get("/api/auth/me", headers=hdrs)
        assert me.status_code == 200
        assert me.json()["role_code"] == expected_role
        dash = client.get("/api/dashboard/overview", headers=hdrs)
        assert dash.status_code == 200
        assert dash.json()["role_code"] == expected_role


def test_client_self_registration_cannot_escalate_role(client):
    res = client.post(
        "/api/auth/register",
        json={
            "email": "attacker@example.com",
            "full_name": "Attacker",
            "password": "StrongPassword123",
            "account_type": "ceo_admin",
        },
    )
    assert res.status_code == 422


def test_strict_client_data_isolation_and_rbac_denials(client):
    ind_hdrs = auth_headers(client, "individual@ssvs-demo.com", "SsvsClient@2026")
    biz_hdrs = auth_headers(client, "business@ssvs-demo.com", "SsvsBiz@2026")
    art_hdrs = auth_headers(client, "article@ssvs-demo.com", "SsvsArticle@2026")

    ind_clients = client.get("/api/clients", headers=ind_hdrs).json()
    biz_clients = client.get("/api/clients", headers=biz_hdrs).json()
    assert len(ind_clients) == 1
    assert len(biz_clients) == 1
    biz_id = biz_clients[0]["id"]

    # Individual client cannot view Business client's profile, invoices, or messages
    assert client.get(f"/api/clients/{biz_id}", headers=ind_hdrs).status_code == 403
    assert client.get(f"/api/billing/invoices?client_id={biz_id}", headers=ind_hdrs).status_code == 403
    assert client.get(f"/api/communication/messages?client_id={biz_id}", headers=ind_hdrs).status_code == 403

    # Clients & Article Assistants cannot access CEO admin endpoints or employee creation
    assert client.get("/api/admin/audit-logs", headers=ind_hdrs).status_code == 403
    assert client.get("/api/admin/audit-logs", headers=art_hdrs).status_code == 403
    assert client.get("/api/billing/invoices", headers=art_hdrs).status_code == 403
    assert client.get("/api/compliance/payroll", headers=art_hdrs).status_code == 403
