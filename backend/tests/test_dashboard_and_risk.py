from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property
from app.models.tenant import Tenant


def test_dashboard_and_risk_score(
    client: TestClient, db_session: Session, admin_user, admin_headers: dict[str, str]
) -> None:
    prop = Property(
        title="Park View 2B",
        address="55 Park Ave",
        city="Boston",
        state="MA",
        postal_code="02116",
        property_type="apartment",
        monthly_rent=2500.0,
        security_deposit=5000.0,
        status="OCCUPIED",
        owner_id=admin_user.id,
    )
    tenant = Tenant(
        full_name="Maya Lin",
        email="maya@example.com",
        phone="+1-555-9999",
        id_proof_number="DL-9999",
        owner_id=admin_user.id,
    )
    db_session.add_all([prop, tenant])
    db_session.flush()

    lease = Lease(
        property_id=prop.id,
        tenant_id=tenant.id,
        start_date=date.today() - timedelta(days=90),
        end_date=date.today() + timedelta(days=275),
        monthly_rent=2500.0,
        due_day_of_month=1,
        status="ACTIVE",
    )
    db_session.add(lease)
    db_session.flush()

    p_paid = Payment(
        lease_id=lease.id,
        amount_due=2500.0,
        amount_paid=2500.0,
        due_date=date.today() - timedelta(days=30),
        paid_date=date.today() - timedelta(days=30),
        method="BANK_TRANSFER",
        status="PAID",
    )
    p_overdue = Payment(
        lease_id=lease.id,
        amount_due=2500.0,
        amount_paid=0.0,
        due_date=date.today() - timedelta(days=10),
        status="OVERDUE",
    )
    db_session.add_all([p_paid, p_overdue])
    db_session.commit()

    summary = client.get("/api/v1/dashboard/summary", headers=admin_headers)
    assert summary.status_code == 200
    data = summary.json()
    assert data["summary"]["total_properties"] == 1
    assert data["summary"]["overdue_count"] == 1
    assert len(data["top_late_payers"]) == 1

    trend = client.get("/api/v1/dashboard/collection-trend?months=6", headers=admin_headers)
    assert trend.status_code == 200
    assert len(trend.json()) == 6

    ageing = client.get("/api/v1/dashboard/ageing", headers=admin_headers)
    assert ageing.status_code == 200
    assert len(ageing.json()) == 4

    risk = client.get(f"/api/v1/tenants/{tenant.id}/risk-score", headers=admin_headers)
    assert risk.status_code == 200
    assert risk.json()["risk_level"] in ("MEDIUM", "HIGH")
    assert risk.json()["late_or_overdue_count"] == 1
