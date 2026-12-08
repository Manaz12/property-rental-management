from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property
from app.models.tenant import Tenant


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_login_and_me(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newadmin@example.com",
            "password": "Password@123",
            "full_name": "New Admin",
            "role": "ADMIN",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "newadmin@example.com"
    assert me.json()["role"] == "ADMIN"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "newadmin@example.com", "password": "Password@123"},
    )
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_invalid_login_returns_401(client: TestClient, admin_user) -> None:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@test.com", "password": "WrongPassword"},
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_rbac_tenant_cannot_access_admin_endpoints(
    client: TestClient, tenant_headers: dict[str, str]
) -> None:
    assert client.get("/api/v1/properties", headers=tenant_headers).status_code == 403
    assert client.get("/api/v1/tenants", headers=tenant_headers).status_code == 403
    assert client.get("/api/v1/dashboard/summary", headers=tenant_headers).status_code == 403
    assert client.post("/api/v1/reminders/run", headers=tenant_headers).status_code == 403


def test_tenant_data_isolation(
    client: TestClient,
    db_session: Session,
    tenant_headers: dict[str, str],
    tenant_user_and_profile,
) -> None:
    _, tenant1 = tenant_user_and_profile

    other_tenant = Tenant(
        full_name="Other Tenant",
        email="other@test.com",
        phone="+1-555-2222",
        id_proof_number="ID-2222",
    )
    prop1 = Property(
        title="Unit A",
        address="1 Main St",
        city="Austin",
        state="TX",
        postal_code="78701",
        property_type="apartment",
        monthly_rent=2000.0,
        security_deposit=2000.0,
        status="OCCUPIED",
    )
    prop2 = Property(
        title="Unit B",
        address="2 Main St",
        city="Austin",
        state="TX",
        postal_code="78701",
        property_type="apartment",
        monthly_rent=2200.0,
        security_deposit=2200.0,
        status="OCCUPIED",
    )
    db_session.add_all([other_tenant, prop1, prop2])
    db_session.flush()

    lease1 = Lease(
        property_id=prop1.id,
        tenant_id=tenant1.id,
        start_date=date.today() - timedelta(days=30),
        end_date=date.today() + timedelta(days=330),
        monthly_rent=2000.0,
        due_day_of_month=1,
        status="ACTIVE",
    )
    lease2 = Lease(
        property_id=prop2.id,
        tenant_id=other_tenant.id,
        start_date=date.today() - timedelta(days=30),
        end_date=date.today() + timedelta(days=330),
        monthly_rent=2200.0,
        due_day_of_month=1,
        status="ACTIVE",
    )
    db_session.add_all([lease1, lease2])
    db_session.flush()

    p1 = Payment(lease_id=lease1.id, amount_due=2000.0, due_date=date.today(), status="PENDING")
    p2 = Payment(lease_id=lease2.id, amount_due=2200.0, due_date=date.today(), status="PENDING")
    db_session.add_all([p1, p2])
    db_session.commit()

    # Tenant1 only sees their own lease and payment
    leases_res = client.get("/api/v1/leases", headers=tenant_headers)
    assert leases_res.status_code == 200
    assert leases_res.json()["total"] == 1
    assert leases_res.json()["items"][0]["id"] == lease1.id

    payments_res = client.get("/api/v1/payments", headers=tenant_headers)
    assert payments_res.status_code == 200
    assert payments_res.json()["total"] == 1
    assert payments_res.json()["items"][0]["id"] == p1.id

    # Tenant1 cannot access Tenant2's payment or receipt
    assert client.get(f"/api/v1/payments/{p2.id}", headers=tenant_headers).status_code == 403
    assert client.get(f"/api/v1/payments/{p2.id}/receipt", headers=tenant_headers).status_code == 403
    assert client.get(f"/api/v1/tenants/{other_tenant.id}/risk-score", headers=tenant_headers).status_code == 403


def test_admin_workspace_isolation(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    # Admin 1 creates a property
    res = client.post(
        "/api/v1/properties",
        headers=admin_headers,
        json={
            "title": "Admin1 Flat",
            "address": "1 MG Road",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postal_code": "560001",
            "property_type": "apartment",
            "monthly_rent": 25000.0,
            "security_deposit": 75000.0,
        },
    )
    assert res.status_code == 201

    # Admin 2 registers with their own email -> starts with clean 0-property workspace
    reg2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "realowner@example.in",
            "password": "Password@123",
            "full_name": "Real Owner",
            "role": "ADMIN",
        },
    )
    assert reg2.status_code == 201
    h2 = {"Authorization": f"Bearer {reg2.json()['access_token']}"}

    props2 = client.get("/api/v1/properties", headers=h2)
    assert props2.status_code == 200
    assert props2.json()["total"] == 0
