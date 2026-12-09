"""Local AI PDF extraction, classification, completeness checks, and authorized search tests."""

import pymupdf

from .conftest import auth_headers


def test_ai_extraction_completeness_and_authorized_search(client):
    biz_hdrs = auth_headers(client, "business@ssvs-demo.com", "SsvsBiz@2026")
    ind_hdrs = auth_headers(client, "individual@ssvs-demo.com", "SsvsClient@2026")

    biz_id = client.get("/api/clients", headers=biz_hdrs).json()[0]["id"]

    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 72), "FORM GST REG-06 Certificate of Registration GSTIN 36AAACA1234F1Z5")
    pdf_bytes = doc.tobytes()
    doc.close()

    up = client.post(
        "/api/documents/upload",
        headers=biz_hdrs,
        files={"file": ("gst_cert.pdf", pdf_bytes, "application/pdf")},
        data={"client_id": biz_id, "title": "GST Certificate"},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    ai_res = client.post(f"/api/ai/analyze-document/{doc_id}", headers=biz_hdrs)
    assert ai_res.status_code == 200
    payload = ai_res.json()
    assert payload["suggested_category_code"] == "gst_certificates"
    assert "36AAACA1234F1Z5" in payload["extracted_entities"]["gstins"]
    assert payload["extracted_entities"]["requires_human_review"] is True

    # Authorized search finds it for Business client, NEVER for Individual client
    biz_search = client.get("/api/ai/search?q=36AAACA1234F1Z5", headers=biz_hdrs).json()
    assert len(biz_search["results"]) >= 1
    ind_search = client.get("/api/ai/search?q=36AAACA1234F1Z5", headers=ind_hdrs).json()
    assert len(ind_search["results"]) == 0

    comp = client.get(f"/api/ai/completeness/{biz_id}", headers=biz_hdrs)
    assert comp.status_code == 200
    assert "gst_certificates" in comp.json()["present_categories"]
