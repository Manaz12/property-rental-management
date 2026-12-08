from __future__ import annotations

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

from app.models.payment import Payment


def build_payment_receipt_pdf(payment: Payment) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Header band
    c.setFillColor(colors.HexColor("#1e293b"))
    c.rect(0, height - 1.3 * inch, width, 1.3 * inch, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(0.75 * inch, height - 0.65 * inch, "PROPERTY RENTAL MANAGEMENT")
    c.setFont("Helvetica", 11)
    c.drawString(0.75 * inch, height - 0.95 * inch, "Official Rent Payment Receipt")

    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(width - 0.75 * inch, height - 0.7 * inch, f"RECEIPT #{payment.id:05d}")
    c.setFont("Helvetica", 10)
    c.drawRightString(width - 0.75 * inch, height - 0.95 * inch, f"Status: {payment.status}")

    # Body details
    y = height - 1.85 * inch
    c.setFillColor(colors.HexColor("#0f172a"))

    tenant_name = payment.lease.tenant.full_name if payment.lease and payment.lease.tenant else "N/A"
    tenant_email = payment.lease.tenant.email if payment.lease and payment.lease.tenant else "N/A"
    prop_title = payment.lease.property.title if payment.lease and payment.lease.property else "N/A"
    prop_addr = (
        f"{payment.lease.property.address}, {payment.lease.property.city}"
        if payment.lease and payment.lease.property
        else "N/A"
    )

    rows = [
        ("Tenant Name", tenant_name),
        ("Tenant Email", tenant_email),
        ("Property", prop_title),
        ("Property Address", prop_addr),
        ("Lease ID", f"#{payment.lease_id}"),
        ("Due Date", payment.due_date.isoformat()),
        ("Paid Date", payment.paid_date.isoformat() if payment.paid_date else "Not yet paid"),
        ("Payment Method", payment.method or "N/A"),
        ("Reference No.", payment.reference_no or "N/A"),
    ]

    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.75 * inch, y, "Payment Details")
    y -= 0.15 * inch
    c.setStrokeColor(colors.HexColor("#cbd5e1"))
    c.line(0.75 * inch, y, width - 0.75 * inch, y)
    y -= 0.3 * inch

    for label, value in rows:
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(colors.HexColor("#475569"))
        c.drawString(0.75 * inch, y, f"{label}:")
        c.setFont("Helvetica", 10)
        c.setFillColor(colors.HexColor("#0f172a"))
        c.drawString(2.4 * inch, y, str(value))
        y -= 0.28 * inch

    # Financial summary box
    y -= 0.2 * inch
    c.setFillColor(colors.HexColor("#f8fafc"))
    c.setStrokeColor(colors.HexColor("#cbd5e1"))
    c.roundRect(0.75 * inch, y - 1.05 * inch, width - 1.5 * inch, 1.15 * inch, 6, fill=1, stroke=1)

    remaining = max(0.0, payment.amount_due - payment.amount_paid)
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(1.0 * inch, y - 0.25 * inch, "Amount Due:")
    c.drawRightString(width - 1.0 * inch, y - 0.25 * inch, f"INR {payment.amount_due:,.2f}")

    c.drawString(1.0 * inch, y - 0.55 * inch, "Amount Paid:")
    c.setFillColor(colors.HexColor("#15803d"))
    c.drawRightString(width - 1.0 * inch, y - 0.55 * inch, f"INR {payment.amount_paid:,.2f}")

    c.setFillColor(colors.HexColor("#0f172a"))
    c.drawString(1.0 * inch, y - 0.85 * inch, "Balance Remaining:")
    c.drawRightString(width - 1.0 * inch, y - 0.85 * inch, f"INR {remaining:,.2f}")

    # Footer
    c.setFont("Helvetica-Oblique", 9)
    c.setFillColor(colors.HexColor("#64748b"))
    c.drawString(
        0.75 * inch,
        0.75 * inch,
        "Thank you for your payment. This is a system-generated receipt.",
    )

    c.showPage()
    c.save()
    return buffer.getvalue()
