from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property
from app.models.tenant import Tenant
from app.services.ai_service import validate_reminder_output
from app.services.reminder_service import determine_stage_and_tone


def test_stage_determination_logic() -> None:
    today = date(2026, 6, 10)
    assert determine_stage_and_tone(date(2026, 6, 13), today)[0] == "BEFORE_DUE_3D"
    assert determine_stage_and_tone(date(2026, 6, 10), today)[0] == "DUE_TODAY"
    assert determine_stage_and_tone(date(2026, 6, 7), today)[0] == "OVERDUE_3D"
    assert determine_stage_and_tone(date(2026, 6, 1), today)[0] == "OVERDUE_7D"
    assert determine_stage_and_tone(date(2026, 6, 20), today)[0] is None


def test_ai_output_validation_guardrail() -> None:
    due = date(2026, 6, 1)
    good = "Hi Alex, your rent of $2,500.00 is due on 2026-06-01. Thank you!"
    missing_amount = "Hi Alex, your rent is due on 2026-06-01. Thank you!"
    wrong_date = "Hi Alex, your rent of $2,500.00 is due on 2026-06-05. Thank you!"

    assert validate_reminder_output(good, 2500.0, due) is True
    assert validate_reminder_output(missing_amount, 2500.0, due) is False
    assert validate_reminder_output(wrong_date, 2500.0, due) is False


def test_reminder_preview_queue_edit_send_and_idempotency(
    client: TestClient, db_session: Session, admin_user, admin_headers: dict[str, str]
) -> None:
    prop = Property(
        title="Harbor Studio",
        address="88 Pier Rd",
        city="Seattle",
        state="WA",
        postal_code="98101",
        property_type="studio",
        monthly_rent=1800.0,
        security_deposit=3600.0,
        status="OCCUPIED",
        owner_id=admin_user.id,
    )
    tenant = Tenant(
        full_name="Evan Wright",
        email="evan@example.com",
        phone="+1-555-8888",
        id_proof_number="DL-8888",
        owner_id=admin_user.id,
    )
    db_session.add_all([prop, tenant])
    db_session.flush()

    lease = Lease(
        property_id=prop.id,
        tenant_id=tenant.id,
        start_date=date.today() - timedelta(days=60),
        end_date=date.today() + timedelta(days=300),
        monthly_rent=1800.0,
        due_day_of_month=1,
        status="ACTIVE",
    )
    db_session.add(lease)
    db_session.flush()

    # Payment overdue by 8 days -> triggers OVERDUE_7D
    overdue_payment = Payment(
        lease_id=lease.id,
        amount_due=1800.0,
        amount_paid=0.0,
        due_date=date.today() - timedelta(days=8),
        status="OVERDUE",
    )
    db_session.add(overdue_payment)
    db_session.commit()

    # Preview (falls back deterministically when GEMINI_API_KEY is unset)
    preview = client.post(
        "/api/v1/reminders/preview",
        headers=admin_headers,
        json={"payment_id": overdue_payment.id, "tone": "firm", "channel": "EMAIL"},
    )
    assert preview.status_code == 200
    assert preview.json()["ai_generated"] is False
    assert "₹1,800.00" in preview.json()["message"]

    # Run daily job -> creates and sends 1 reminder
    run1 = client.post("/api/v1/reminders/run", headers=admin_headers)
    assert run1.status_code == 200
    assert run1.json()["created_count"] == 1
    assert run1.json()["sent_count"] == 1

    # Idempotency: running again skips the same stage for the same payment
    run2 = client.post("/api/v1/reminders/run", headers=admin_headers)
    assert run2.status_code == 200
    assert run2.json()["created_count"] == 0
    assert run2.json()["skipped_count"] >= 1

    # List, regenerate, edit
    rem_list = client.get("/api/v1/reminders", headers=admin_headers).json()["items"]
    assert len(rem_list) == 1
    rid = rem_list[0]["id"]

    regen = client.post(
        f"/api/v1/reminders/{rid}/regenerate",
        headers=admin_headers,
        json={"tone": "friendly"},
    )
    assert regen.status_code == 200
    assert regen.json()["tone"] == "friendly"

    edit = client.put(
        f"/api/v1/reminders/{rid}",
        headers=admin_headers,
        json={"message": "Custom edited reminder for $1,800.00 due soon."},
    )
    assert edit.status_code == 200
    assert "Custom edited reminder" in edit.json()["message"]
