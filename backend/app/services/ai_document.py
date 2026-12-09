"""Local AI & Document Automation: PDF extraction, optional Tesseract OCR, classification, and info extraction."""

from io import BytesIO
import re
import shutil
from typing import Any, Dict, List

import pymupdf as fitz
from PIL import Image

AI_REVIEW_DISCLAIMER = (
    "AI-generated suggestion only — requires verification and approval by an authorized CA or employee "
    "before any accounting, tax, or statutory action."
)

CATEGORY_RULES = [
    ("pan", ["income tax department", "permanent account number", "govt. of india", "pan card"]),
    ("aadhaar", ["unique identification authority", "uidai", "aadhaar", "enrollment no"]),
    ("gst_certificates", ["certificate of registration", "form gst reg", "gstin", "goods and services tax"]),
    ("form_16", ["form no. 16", "form 16", "certificate under section 203", "part a", "part b"]),
    ("tds_documents", ["form 26q", "form 24q", "form 27q", "challan 281", "tds deduction", "tan"]),
    ("income_tax", ["itr-", "indian income tax return", "acknowledgement", "assessment year", "26as", "ais"]),
    ("bank_statements", ["account statement", "opening balance", "closing balance", "ifsc", "debit", "credit"]),
    ("financial_statements", ["balance sheet", "profit and loss", "trial balance", "schedule iii", "depreciation"]),
    ("audit_documents", ["form 3cd", "form 3ca", "form 3cb", "independent auditor", "statutory audit", "udin"]),
    ("mca_roc", ["form aoc-4", "mgt-7", "ministry of corporate affairs", "roc", "dir-3 kyc", "cin"]),
    ("company_registration", ["certificate of incorporation", "memorandum of association", "articles of association", "llp agreement"]),
    ("invoices", ["tax invoice", "cgst", "sgst", "igst", "sac", "hsn", "bill to", "total payable"]),
    ("agreements", ["agreement", "witnesseth", "hereby agreed", "memorandum of understanding", "lease deed"]),
]


def is_tesseract_available() -> bool:
    """Return True if Tesseract OCR binary is installed on the host."""
    return shutil.which("tesseract") is not None


def extract_text_from_document(data: bytes, mime_type: str, filename: str) -> Dict[str, Any]:
    """Extract text locally from PDFs or images (with OCR fallback when Tesseract is available)."""
    text_parts: List[str] = []
    method = "none"
    ocr_used = False
    warnings: List[str] = []

    lower_name = filename.lower()
    if mime_type == "application/pdf" or lower_name.endswith(".pdf"):
        try:
            doc = fitz.open(stream=data, filetype="pdf")
            for page in doc:
                page_txt = page.get_text("text").strip()
                if page_txt:
                    text_parts.append(page_txt)
            method = "pymupdf_text"
            if not text_parts:
                # Scanned PDF: render first 3 pages and try OCR if Tesseract is installed
                if is_tesseract_available():
                    import pytesseract

                    for idx, page in enumerate(doc):
                        if idx >= 3:
                            break
                        pix = page.get_pixmap(dpi=200)
                        img = Image.open(BytesIO(pix.tobytes("png")))
                        ocr_txt = pytesseract.image_to_string(img).strip()
                        if ocr_txt:
                            text_parts.append(ocr_txt)
                    ocr_used = True
                    method = "pymupdf_tesseract_ocr"
                else:
                    warnings.append(
                        "PDF appears scanned (no embedded text) and Tesseract OCR binary is not installed on this host."
                    )
            doc.close()
        except Exception as exc:
            warnings.append(f"PDF extraction warning: {type(exc).__name__}")
    elif mime_type.startswith("image/") or any(lower_name.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".webp")):
        try:
            img = Image.open(BytesIO(data))
            if is_tesseract_available():
                import pytesseract

                ocr_txt = pytesseract.image_to_string(img).strip()
                if ocr_txt:
                    text_parts.append(ocr_txt)
                ocr_used = True
                method = "pillow_tesseract_ocr"
            else:
                method = "pillow_metadata_only"
                warnings.append(
                    f"Image validated ({img.width}x{img.height}px {img.format}); Tesseract OCR binary is not installed for text extraction."
                )
        except Exception as exc:
            warnings.append(f"Image processing warning: {type(exc).__name__}")
    elif mime_type == "text/csv" or lower_name.endswith(".csv"):
        try:
            text_parts.append(data.decode("utf-8", errors="ignore")[:20000])
            method = "csv_text"
        except Exception:
            pass

    full_text = "\n".join(text_parts).strip()
    return {
        "extracted_text": full_text[:30000],
        "method": method,
        "ocr_used": ocr_used,
        "tesseract_available": is_tesseract_available(),
        "warnings": warnings,
    }


def classify_document_text(filename: str, text: str) -> tuple[str, float]:
    """Classify a document into a CA category code using filename + extracted text signals."""
    combined = f"{filename}\n{text}".lower()
    best_code = "other"
    best_hits = 0

    for code, keywords in CATEGORY_RULES:
        hits = sum(1 for kw in keywords if kw in combined)
        if code.replace("_", " ") in combined or code.replace("_", "") in combined:
            hits += 2
        if hits > best_hits:
            best_hits = hits
            best_code = code

    confidence = min(0.95, 0.35 + best_hits * 0.15) if best_hits > 0 else 0.25
    return best_code, round(confidence, 3)


def extract_structured_entities(text: str) -> Dict[str, Any]:
    """Extract common Indian tax & corporate identifiers from text as reviewable suggestions."""
    pans = sorted(set(re.findall(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", text)))
    gstins = sorted(set(re.findall(r"\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b", text)))
    tans = sorted(set(re.findall(r"\b[A-Z]{4}[0-9]{5}[A-Z]\b", text)))
    cins = sorted(set(re.findall(r"\b[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}\b", text)))
    ays = sorted(set(re.findall(r"\b(?:AY|FY)\s*20\d{2}[-–]\d{2,4}\b", text, flags=re.IGNORECASE)))
    dates = sorted(set(re.findall(r"\b\d{2}[-/]\d{2}[-/]\d{4}\b", text)))[:10]
    amounts = sorted(set(re.findall(r"(?:₹|INR|Rs\.?)\s*[0-9,]+(?:\.[0-9]{1,2})?", text)))[:10]

    return {
        "pans": pans,
        "gstins": gstins,
        "tans": tans,
        "cins": cins,
        "assessment_or_fy": ays,
        "dates": dates,
        "amounts": amounts,
        "requires_human_review": True,
        "disclaimer": AI_REVIEW_DISCLAIMER,
    }


def analyze_document_bytes(filename: str, mime_type: str, data: bytes) -> Dict[str, Any]:
    """Run full local extraction, classification, and entity detection on an uploaded file."""
    extraction = extract_text_from_document(data, mime_type, filename)
    text = extraction["extracted_text"]
    category_code, confidence = classify_document_text(filename, text)
    entities = extract_structured_entities(text)

    suggested_tasks = []
    if category_code == "bank_statements":
        suggested_tasks.append("Reconcile bank statement entries against books of accounts")
    elif category_code in {"gst_certificates", "invoices"}:
        suggested_tasks.append("Verify GSTIN and match invoices for GSTR-1 / GSTR-3B reconciliation")
    elif category_code in {"form_16", "income_tax"}:
        suggested_tasks.append("Cross-check Form 16 / AIS figures and prepare draft ITR computation")
    elif category_code == "tds_documents":
        suggested_tasks.append("Verify TDS challan 281 mapping and quarterly return status")

    return {
        "extracted_text": text,
        "extraction_method": extraction["method"],
        "ocr_used": extraction["ocr_used"],
        "tesseract_available": extraction["tesseract_available"],
        "warnings": extraction["warnings"],
        "suggested_category_code": category_code,
        "confidence": confidence,
        "extracted_entities": entities,
        "suggested_tasks": suggested_tasks,
        "disclaimer": AI_REVIEW_DISCLAIMER,
    }


def answer_tax_helpdesk_query(query: str) -> Dict[str, Any]:
    """Provide grounded, configurable CA practice helpdesk guidance (non-binding)."""
    q = query.lower()
    if any(k in q for k in ("itr", "income tax", "form 16", "ais")):
        answer = (
            "Common documents for Income Tax Return preparation include PAN, Aadhaar, Form 16/16A, "
            "Bank Statements for the full financial year, AIS/TIS & Form 26AS, capital gains statements, "
            "and deduction proofs (80C/80D/home loan interest). Please upload them to your Document Vault "
            "for review by your assigned Chartered Accountant."
        )
    elif any(k in q for k in ("gst", "gstr", "itc", "3b", "gstr-1")):
        answer = (
            "Standard monthly GST tracking typically covers GSTR-1 (outward supplies, generally 11th of "
            "following month) and GSTR-3B (summary return & tax payment, generally 20th, subject to QRMP "
            "or statutory notifications). Upload sales/purchase registers for CA reconciliation before filing."
        )
    elif any(k in q for k in ("tds", "26q", "24q", "194")):
        answer = (
            "TDS compliance involves monthly challan deposit tracking (typically 7th of following month) "
            "and quarterly return preparation (Form 24Q/26Q/27Q). Exact section rates (e.g., 194C/194J/194I) "
            "are verified by your assigned CA against current statutory provisions."
        )
    elif any(k in q for k in ("audit", "3cd", "44ab", "statutory")):
        answer = (
            "For Tax or Statutory Audits, please keep your Trial Balance, Audited/Draft Financial Statements, "
            "Fixed Asset Register, GST annual reconciliation, and TDS challans ready in the Audit folder."
        )
    elif any(k in q for k in ("mca", "roc", "aoc", "mgt", "din", "kyc")):
        answer = (
            "Annual MCA/ROC tracking typically covers DIR-3 KYC, AOC-4 (Financial Statements), and MGT-7/7A "
            "(Annual Return) along with valid Director DSC tokens tracked in the DSC Inventory module."
        )
    else:
        answer = (
            "Thank you for contacting SSVS Associates. You can upload requested documents in your Document Vault, "
            "track due dates in the Compliance Calendar, or submit a Client Request for direct partner/CA assistance."
        )

    return {
        "reply": answer,
        "is_suggestion_only": True,
        "disclaimer": AI_REVIEW_DISCLAIMER,
    }
