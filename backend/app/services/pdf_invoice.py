"""Generate downloadable Tax Invoice PDFs using PyMuPDF (fitz)."""

from typing import Any, Dict, List

import pymupdf as fitz


def generate_invoice_pdf(
    *,
    firm_name: str,
    firm_address: str,
    firm_gstin: str,
    firm_email: str,
    invoice_number: str,
    issue_date: str,
    due_date: str,
    payment_status: str,
    client_name: str,
    client_gstin: str | None,
    client_address: str | None,
    items: List[Dict[str, Any]],
    subtotal: float,
    cgst_rate: float,
    sgst_rate: float,
    igst_rate: float,
    cgst_amount: float,
    sgst_amount: float,
    igst_amount: float,
    total_amount: float,
    amount_paid: float,
    notes: str | None = None,
) -> bytes:
    """Render a clean, professional A4 Tax Invoice PDF in memory and return PDF bytes."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4

    navy = (0.043, 0.098, 0.173)
    gold = (0.831, 0.686, 0.216)
    slate = (0.28, 0.33, 0.41)
    light_bg = (0.96, 0.97, 0.98)

    # Top header banner
    page.draw_rect(fitz.Rect(0, 0, 595, 110), color=navy, fill=navy)
    page.draw_rect(fitz.Rect(0, 106, 595, 110), color=gold, fill=gold)

    page.insert_text((40, 44), firm_name, fontsize=20, fontname="helv", color=(1, 1, 1))
    page.insert_text((40, 64), "Chartered Accountants & Tax Consultants", fontsize=10, color=gold)
    page.insert_text((40, 82), f"{firm_address[:72]} | {firm_email}", fontsize=8.5, color=(0.85, 0.88, 0.92))
    page.insert_text((40, 96), f"Firm GSTIN: {firm_gstin}", fontsize=8.5, color=(0.85, 0.88, 0.92))

    page.insert_text((430, 44), "TAX INVOICE", fontsize=16, color=gold)
    page.insert_text((430, 64), f"No: {invoice_number}", fontsize=9.5, color=(1, 1, 1))
    page.insert_text((430, 79), f"Date: {issue_date}", fontsize=9, color=(0.88, 0.9, 0.94))
    page.insert_text((430, 93), f"Due: {due_date} | {payment_status.upper()}", fontsize=8.5, color=gold)

    # Bill To Box
    page.draw_rect(fitz.Rect(40, 130, 555, 205), color=(0.85, 0.88, 0.92), fill=light_bg)
    page.insert_text((52, 148), "BILLED TO CLIENT", fontsize=8.5, color=slate)
    page.insert_text((52, 166), client_name, fontsize=12, color=navy)
    page.insert_text((52, 182), f"GSTIN: {client_gstin or 'Unregistered / Individual'}", fontsize=9, color=slate)
    page.insert_text((52, 196), f"Address: {(client_address or 'On Record')[:80]}", fontsize=8.5, color=slate)

    # Line items header
    y = 228
    page.draw_rect(fitz.Rect(40, y, 555, y + 24), color=navy, fill=navy)
    page.insert_text((48, y + 16), "#", fontsize=9, color=(1, 1, 1))
    page.insert_text((70, y + 16), "Description of Professional Services", fontsize=9, color=(1, 1, 1))
    page.insert_text((340, y + 16), "SAC", fontsize=9, color=(1, 1, 1))
    page.insert_text((395, y + 16), "Qty", fontsize=9, color=(1, 1, 1))
    page.insert_text((440, y + 16), "Rate (INR)", fontsize=9, color=(1, 1, 1))
    page.insert_text((502, y + 16), "Amount", fontsize=9, color=(1, 1, 1))

    y += 32
    for idx, item in enumerate(items, start=1):
        if idx % 2 == 0:
            page.draw_rect(fitz.Rect(40, y - 10, 555, y + 12), color=light_bg, fill=light_bg)
        desc = str(item.get("description", ""))[:52]
        page.insert_text((48, y + 4), str(idx), fontsize=9, color=navy)
        page.insert_text((70, y + 4), desc, fontsize=9, color=navy)
        page.insert_text((340, y + 4), str(item.get("sac_code") or "998221"), fontsize=8.5, color=slate)
        page.insert_text((395, y + 4), f"{float(item.get('quantity', 1)):g}", fontsize=9, color=slate)
        page.insert_text((440, y + 4), f"{float(item.get('unit_price', 0)):,.2f}", fontsize=9, color=slate)
        page.insert_text((500, y + 4), f"{float(item.get('amount', 0)):,.2f}", fontsize=9, color=navy)
        y += 24
        if y > 650:
            break

    # Totals summary
    y = max(y + 20, 420)
    page.draw_rect(fitz.Rect(330, y, 555, y + 125), color=(0.85, 0.88, 0.92), fill=light_bg)
    page.insert_text((345, y + 22), "Subtotal:", fontsize=9.5, color=slate)
    page.insert_text((475, y + 22), f"INR {subtotal:,.2f}", fontsize=9.5, color=navy)
    page.insert_text((345, y + 40), f"CGST ({cgst_rate:g}%):", fontsize=9.5, color=slate)
    page.insert_text((475, y + 40), f"INR {cgst_amount:,.2f}", fontsize=9.5, color=navy)
    page.insert_text((345, y + 58), f"SGST ({sgst_rate:g}%):", fontsize=9.5, color=slate)
    page.insert_text((475, y + 58), f"INR {sgst_amount:,.2f}", fontsize=9.5, color=navy)
    if igst_amount > 0:
        page.insert_text((345, y + 76), f"IGST ({igst_rate:g}%):", fontsize=9.5, color=slate)
        page.insert_text((475, y + 76), f"INR {igst_amount:,.2f}", fontsize=9.5, color=navy)
    page.draw_line((345, y + 86), (542, y + 86), color=navy, width=1.2)
    page.insert_text((345, y + 104), "Total Invoice:", fontsize=11, color=navy)
    page.insert_text((468, y + 104), f"INR {total_amount:,.2f}", fontsize=11, color=navy)
    page.insert_text((345, y + 120), f"Paid: INR {amount_paid:,.2f} | Bal: INR {max(0.0, total_amount - amount_paid):,.2f}", fontsize=8.5, color=slate)

    if notes:
        page.insert_text((40, y + 20), "Notes / Terms:", fontsize=9, color=navy)
        page.insert_text((40, y + 36), notes[:110], fontsize=8.5, color=slate)

    page.insert_text(
        (40, 808),
        f"Generated by {firm_name} Practice Management Platform • System Generated Tax Invoice",
        fontsize=8,
        color=slate,
    )

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
