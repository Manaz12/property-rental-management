from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient


def _setup_lease(client: TestClient, admin_headers: dict[str, str]) -> int:
    prop = client.post(
        "/api/v1/properties",
        headers=admin_headers,
        json={
            "title": "Cedar Apt 1A",
            "address": "10 Cedar Rd",
            "city": "Seattle",
            "state": "WA",
            "postal_code": "98101",
            "property_type": "apartment",
            "monthly_rent": 2000.0,
            "security_deposit": 4000.0,
        },
    ).json()
    tenant = client.post(
        "/api/v1/tenants",
        headers=admin_headers,
        json={
            "full_name": "Claire Davis",
            "email": "claire@example.com",
            "phone": "+1-555-7777",
            "id_proof_number": "DL-7777",
        },
    ).json()
    lease = client.post(
        "/api/v1/leases",
        headers=admin_headers,
        json={
            "property_id": prop["id"],
            "tenant_id": tenant["id"],
            "start_date": (date.today() - timedelta(days=60)).isoformat(),
            "end_date": (date.today() + timedelta(days=300)).isoformat(),
            "monthly_rent": 2000.0,
            "due_day_of_month": 1,
            "deposit_paid": 4000.0,
        },
    ).json()
    return lease["id"]


def test_generate_dues_partial_full_payment_receipt_and_csv(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    lease_id = _setup_lease(client, admin_headers)

    today = date.today()
    dues_res = client.post(
        f"/api/v1/payments/generate-dues?year={today.year}&month={today.month}",
        headers=admin_headers,
    )
    assert dues_res.status_code == 200
    assert dues_res.json()["created_count"] == 1

    # Idempotent: running again for same month creates 0 new dues
    dues_res_2 = client.post(
        f"/api/v1/payments/generate-dues?year={today.year}&month={today.month}",
        headers=admin_headers,
    )
    assert dues_res_2.status_code == 200
    assert dues_res_2.json()["created_count"] == 0

    payments = client.get("/api/v1/payments", headers=admin_headers).json()["items"]
    assert len(payments) == 1
    pid = payments[0]["id"]

    # Partial payment
    part = client.post(
        f"/api/v1/payments/{pid}/record",
        headers=admin_headers,
        json={"amount_paid": 800.0, "method": "UPI", "reference_no": "UPI-1"},
    )
    assert part.status_code == 200
    assert part.json()["status"] == "PARTIAL"
    assert part.json()["amount_paid"] == 800.0

    # Complete payment
    full = client.post(
        f"/api/v1/payments/{pid}/record",
        headers=admin_headers,
        json={"amount_paid": 1200.0, "method": "BANK_TRANSFER", "reference_no": "WIRE-2"},
    )
    assert full.status_code == 200
    assert full.json()["status"] == "PAID"
    assert full.json()["amount_paid"] == 2000.0

    # PDF receipt
    receipt = client.get(f"/api/v1/payments/{pid}/receipt", headers=admin_headers)
    assert receipt.status_code == 200
    assert receipt.headers["content-type"] == "application/pdf"
    assert receipt.content.startswith(b"%PDF")

    # CSV export
    csv_res = client.get("/api/v1/payments/export", headers=admin_headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Claire Davis" in csv_res.text

    # Create and void another payment
    extra = client.post(
        "/api/v1/payments",
        headers=admin_headers,
        json={
            "lease_id": lease_id,
            "amount_due": 500.0,
            "due_date": (today - timedelta(days=5)).isoformat(),
        },
    )
    assert extra.status_code == 201
    assert extra.json()["status"] == "OVERDUE"

    void_res = client.post(
        f"/api/v1/payments/{extra.json()['id']}/void", headers=admin_headers
    )
    assert void_res.status_code == 200
    assert void_res.json()["status"] == "VOID"
