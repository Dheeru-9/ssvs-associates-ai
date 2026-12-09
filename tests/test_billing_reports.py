"""Billing GST calculations, PDF generation, communication internal-note isolation, and contact form tests."""

from datetime import date, timedelta

from .conftest import auth_headers


def test_invoice_gst_math_pdf_and_payment_flow(client):
    ca_hdrs = auth_headers(client, "ca@ssvs-demo.com", "SsvsCa@2026")
    biz_hdrs = auth_headers(client, "business@ssvs-demo.com", "SsvsBiz@2026")

    biz_id = client.get("/api/clients", headers=biz_hdrs).json()[0]["id"]
    inv_res = client.post(
        "/api/billing/invoices",
        headers=ca_hdrs,
        json={
            "client_id": biz_id,
            "issue_date": date.today().isoformat(),
            "due_date": (date.today() + timedelta(days=15)).isoformat(),
            "cgst_rate": 9.0,
            "sgst_rate": 9.0,
            "igst_rate": 0.0,
            "items": [
                {"description": "Tax Audit Fee", "quantity": 1, "unit_price": 40000},
                {"description": "ROC Filing", "quantity": 2, "unit_price": 2500},
            ],
        },
    )
    assert inv_res.status_code == 201, inv_res.text
    inv = inv_res.json()
    assert inv["subtotal"] == 45000.0
    assert inv["cgst_amount"] == 4050.0
    assert inv["sgst_amount"] == 4050.0
    assert inv["total_amount"] == 53100.0

    # Business client can download their own invoice PDF
    pdf = client.get(f"/api/billing/invoices/{inv['id']}/pdf", headers=biz_hdrs)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    # Record partial & full payment
    p1 = client.post(
        f"/api/billing/invoices/{inv['id']}/payments",
        headers=ca_hdrs,
        json={"payment_date": date.today().isoformat(), "amount": 20000, "payment_mode": "upi"},
    )
    assert p1.status_code == 201
    assert p1.json()["payment_status"] == "partially_paid"

    p2 = client.post(
        f"/api/billing/invoices/{inv['id']}/payments",
        headers=ca_hdrs,
        json={"payment_date": date.today().isoformat(), "amount": 33100, "payment_mode": "bank_transfer"},
    )
    assert p2.status_code == 201
    assert p2.json()["payment_status"] == "paid"


def test_internal_notes_hidden_from_clients_and_contact_form(client):
    ca_hdrs = auth_headers(client, "ca@ssvs-demo.com", "SsvsCa@2026")
    biz_hdrs = auth_headers(client, "business@ssvs-demo.com", "SsvsBiz@2026")
    biz_id = client.get("/api/clients", headers=biz_hdrs).json()[0]["id"]

    client.post(
        "/api/communication/messages",
        headers=ca_hdrs,
        json={"client_id": biz_id, "body": "Public message to client", "is_internal_note": False},
    )
    client.post(
        "/api/communication/messages",
        headers=ca_hdrs,
        json={"client_id": biz_id, "body": "SECRET INTERNAL WORKING NOTE", "is_internal_note": True},
    )

    biz_msgs = client.get(f"/api/communication/messages?client_id={biz_id}", headers=biz_hdrs).json()
    assert any(m["body"] == "Public message to client" for m in biz_msgs)
    assert not any("SECRET INTERNAL" in m["body"] for m in biz_msgs)

    # Public contact form + honeypot protection
    ok_contact = client.post(
        "/api/public/contact",
        json={
            "name": "Vikram Reddy",
            "email": "vikram@example.com",
            "service_interest": "GST Services",
            "message": "Looking for monthly GST compliance support.",
            "website_hp": "",
        },
    )
    assert ok_contact.status_code == 201

    spam_contact = client.post(
        "/api/public/contact",
        json={
            "name": "Bot",
            "email": "bot@example.com",
            "message": "Spam message content here",
            "website_hp": "http://spam.link",
        },
    )
    assert spam_contact.status_code == 400
