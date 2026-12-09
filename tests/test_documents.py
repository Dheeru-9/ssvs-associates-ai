"""Document upload, security validation, persistence, versioning, signed download & isolation tests."""

import pymupdf

from .conftest import auth_headers


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_document_upload_persistence_versioning_and_isolation(client):
    ind_hdrs = auth_headers(client, "individual@ssvs-demo.com", "SsvsClient@2026")
    biz_hdrs = auth_headers(client, "business@ssvs-demo.com", "SsvsBiz@2026")
    ca_hdrs = auth_headers(client, "ca@ssvs-demo.com", "SsvsCa@2026")

    pdf_bytes = _make_sample_pdf_bytes("Form No. 16 PAN ABCPD1234E AY 2026-27 Total INR 850000")

    # Reject disallowed extension & spoofed PDF header
    bad_ext = client.post(
        "/api/documents/upload",
        headers=ind_hdrs,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad_ext.status_code == 422

    bad_pdf = client.post(
        "/api/documents/upload",
        headers=ind_hdrs,
        files={"file": ("fake.pdf", b"not-a-real-pdf", "application/pdf")},
    )
    assert bad_pdf.status_code == 422

    # Valid upload by individual client
    up = client.post(
        "/api/documents/upload",
        headers=ind_hdrs,
        files={"file": ("form16_fy26.pdf", pdf_bytes, "application/pdf")},
        data={"folder_path": "/FY2026-27", "title": "Form 16 FY25-26"},
    )
    assert up.status_code == 201, up.text
    doc_id = up.json()["id"]
    assert up.json()["ai_classification"] == "form_16"

    # Re-login simulates browser restart / fresh session -> document persists
    ind_hdrs_relogin = auth_headers(client, "individual@ssvs-demo.com", "SsvsClient@2026")
    listed = client.get("/api/documents", headers=ind_hdrs_relogin).json()
    assert any(d["id"] == doc_id for d in listed)

    # Signed URL & byte download
    signed = client.get(f"/api/documents/{doc_id}/signed-url", headers=ind_hdrs_relogin)
    assert signed.status_code == 200
    dl = client.get(signed.json()["signed_url"])
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF")

    # Business client CANNOT access, get signed URL, or download Individual client's document
    assert client.get(f"/api/documents/{doc_id}", headers=biz_hdrs).status_code == 403
    assert client.get(f"/api/documents/{doc_id}/signed-url", headers=biz_hdrs).status_code == 403
    assert client.get(f"/api/documents/{doc_id}/download", headers=biz_hdrs).status_code == 403

    # Upload v2 & CA review approval
    v2 = client.post(
        f"/api/documents/{doc_id}/versions",
        headers=ind_hdrs_relogin,
        files={"file": ("form16_revised.pdf", pdf_bytes, "application/pdf")},
        data={"change_notes": "Updated Part B"},
    )
    assert v2.status_code == 201
    assert v2.json()["current_version"] == 2

    rev = client.post(
        f"/api/documents/{doc_id}/review",
        headers=ca_hdrs,
        json={"status": "approved", "review_notes": "Verified against AIS"},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "approved"

    # Individual client cannot delete documents
    assert client.delete(f"/api/documents/{doc_id}", headers=ind_hdrs_relogin).status_code == 403
