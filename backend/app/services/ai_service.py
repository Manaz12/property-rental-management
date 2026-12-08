from __future__ import annotations

from datetime import date
from typing import Tuple

from app.core.config import settings
from app.core.logging import logger


def _format_amount_variants(amount: float) -> Tuple[str, str]:
    with_commas = f"{amount:,.2f}"
    plain = f"{amount:.2f}"
    return with_commas, plain


def validate_reminder_output(text: str, amount_remaining: float, due_date: date) -> bool:
    if not text or len(text.strip()) < 20:
        return False
    with_commas, plain = _format_amount_variants(amount_remaining)
    has_amount = (with_commas in text) or (plain in text)
    if not has_amount and amount_remaining.is_integer():
        int_str = f"{int(amount_remaining):,}"
        int_plain = str(int(amount_remaining))
        has_amount = (int_str in text) or (int_plain in text)
    has_date = due_date.isoformat() in text
    return has_amount and has_date


def build_template_reminder(
    tenant_name: str,
    property_title: str,
    amount_remaining: float,
    due_date: date,
    days_overdue: int,
    stage: str,
    tone: str,
) -> str:
    amount_str = f"₹{amount_remaining:,.2f}"
    due_str = due_date.isoformat()

    if stage == "BEFORE_DUE_3D":
        return (
            f"Hi {tenant_name}, this is a friendly reminder that your rent of {amount_str} "
            f"for {property_title} is due on {due_str}. Please pay via UPI or Bank Transfer and let us know if you need any assistance."
        )
    if stage == "DUE_TODAY":
        return (
            f"Hello {tenant_name}, your rent payment of {amount_str} for {property_title} "
            f"is due today ({due_str}). Please complete your payment via UPI/NEFT at your earliest convenience."
        )
    if stage == "OVERDUE_3D":
        if tone == "friendly":
            return (
                f"Hi {tenant_name}, we noticed your rent of {amount_str} for {property_title} "
                f"(due {due_str}) is now {days_overdue} days past due. Please submit payment soon or reach out if there's an issue."
            )
        return (
            f"Dear {tenant_name}, your rent payment of {amount_str} for {property_title} "
            f"was due on {due_str} and is now {days_overdue} days overdue. Kindly arrange payment promptly."
        )
    # OVERDUE_7D or fallback
    return (
        f"Urgent notice for {tenant_name}: your rent of {amount_str} for {property_title} "
        f"(due {due_str}) is {max(days_overdue, 7)} days overdue. Please remit payment immediately "
        f"to avoid potential late fees under your rental agreement."
    )


def generate_reminder_message(
    tenant_name: str,
    property_title: str,
    amount_remaining: float,
    due_date: date,
    days_overdue: int,
    stage: str,
    tone: str,
    payment_history_summary: str,
) -> Tuple[str, bool]:
    """
    Returns (message, ai_generated).
    Uses Gemini if GEMINI_API_KEY is configured and output passes guardrail validation;
    otherwise deterministically falls back to template.
    """
    if not settings.GEMINI_API_KEY:
        return (
            build_template_reminder(
                tenant_name, property_title, amount_remaining, due_date, days_overdue, stage, tone
            ),
            False,
        )

    prompt = (
        "You are a professional property management assistant. Write a short, polite, personalized "
        "rent reminder message (2-4 sentences, max 80 words).\n"
        "STRICT RULES:\n"
        f"- You MUST include the exact amount: ₹{amount_remaining:,.2f}\n"
        f"- You MUST include the exact due date: {due_date.isoformat()}\n"
        "- Do NOT invent any late fee amounts, discounts, or dates.\n"
        "- Do NOT include a subject line or markdown formatting.\n\n"
        f"Context:\n"
        f"- Tenant Name: {tenant_name}\n"
        f"- Property: {property_title}\n"
        f"- Amount Due: ₹{amount_remaining:,.2f}\n"
        f"- Due Date: {due_date.isoformat()}\n"
        f"- Days Overdue: {days_overdue}\n"
        f"- Reminder Stage: {stage}\n"
        f"- Preferred Tone: {tone}\n"
        f"- Payment History: {payment_history_summary}\n"
    )
    if stage == "OVERDUE_7D":
        prompt += "- Mention that a possible late fee may apply per the lease agreement.\n"

    try:
        from google import genai  # type: ignore

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
        )
        candidate = (response.text or "").strip()
        if validate_reminder_output(candidate, amount_remaining, due_date):
            return candidate, True
        logger.warning("Gemini output failed guardrail validation; using template fallback.")
    except Exception as exc:
        logger.warning(f"Gemini generation failed ({exc}); using template fallback.")

    return (
        build_template_reminder(
            tenant_name, property_title, amount_remaining, due_date, days_overdue, stage, tone
        ),
        False,
    )


def generate_risk_explanation(
    tenant_name: str,
    risk_level: str,
    total_payments: int,
    late_count: int,
    partial_count: int,
    on_time_rate: float,
) -> Tuple[str, bool]:
    fallback = (
        f"{tenant_name} has a {on_time_rate:.0f}% on-time payment rate across "
        f"{total_payments} invoice(s) with {late_count} late/overdue and {partial_count} partial payment(s)."
    )
    if not settings.GEMINI_API_KEY:
        return fallback, False

    prompt = (
        "Write a single concise sentence (max 25 words) explaining this tenant's rent payment risk:\n"
        f"Tenant: {tenant_name}, Risk: {risk_level}, Total Invoices: {total_payments}, "
        f"Late/Overdue: {late_count}, Partial: {partial_count}, On-time Rate: {on_time_rate:.0f}%."
    )
    try:
        from google import genai  # type: ignore

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
        )
        text = (response.text or "").strip()
        if text:
            return text, True
    except Exception as exc:
        logger.warning(f"Gemini risk explanation failed ({exc}); using deterministic explanation.")

    return fallback, False
