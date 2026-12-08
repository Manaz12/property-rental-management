from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient


def test_property_crud_and_filters(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    create_res = client.post(
        "/api/v1/properties",
        headers=admin_headers,
        json={
            "title": "Sunset Loft",
            "address": "100 Sunset Blvd",
            "city": "Austin",
            "state": "TX",
            "postal_code": "78701",
            "property_type": "apartment",
            "bedrooms": 2,
            "bathrooms": 2.0,
            "area_sqft": 1100,
            "monthly_rent": 2400.0,
            "security_deposit": 4800.0,
            "status": "AVAILABLE",
            "description": "Sunny unit",
        },
    )
    assert create_res.status_code == 201
    prop_id = create_res.json()["id"]

    # List & filter
    list_res = client.get(
        "/api/v1/properties?search=Sunset&city=Austin&property_type=apartment",
        headers=admin_headers,
    )
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    # Detail
    detail_res = client.get(f"/api/v1/properties/{prop_id}", headers=admin_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["title"] == "Sunset Loft"
    assert detail_res.json()["active_lease"] is None

    # Update
    upd_res = client.put(
        f"/api/v1/properties/{prop_id}",
        headers=admin_headers,
        json={"monthly_rent": 2550.0},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["monthly_rent"] == 2550.0

    # Delete
    del_res = client.delete(f"/api/v1/properties/{prop_id}", headers=admin_headers)
    assert del_res.status_code == 200


def test_lease_conflict_and_property_status_sync(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    prop = client.post(
        "/api/v1/properties",
        headers=admin_headers,
        json={
            "title": "Maple House",
            "address": "22 Maple St",
            "city": "Denver",
            "state": "CO",
            "postal_code": "80202",
            "property_type": "house",
            "monthly_rent": 3000.0,
            "security_deposit": 6000.0,
        },
    ).json()

    t1 = client.post(
        "/api/v1/tenants",
        headers=admin_headers,
        json={
            "full_name": "Alice Smith",
            "email": "alice@example.com",
            "phone": "+1-555-3000",
            "id_proof_number": "DL-3000",
        },
    ).json()
    t2 = client.post(
        "/api/v1/tenants",
        headers=admin_headers,
        json={
            "full_name": "Bob Jones",
            "email": "bob@example.com",
            "phone": "+1-555-4000",
            "id_proof_number": "DL-4000",
        },
    ).json()

    start = date.today().isoformat()
    end = (date.today() + timedelta(days=365)).isoformat()

    lease1 = client.post(
        "/api/v1/leases",
        headers=admin_headers,
        json={
            "property_id": prop["id"],
            "tenant_id": t1["id"],
            "start_date": start,
            "end_date": end,
            "monthly_rent": 3000.0,
            "due_day_of_month": 1,
            "deposit_paid": 6000.0,
        },
    )
    assert lease1.status_code == 201
    lease_id = lease1.json()["id"]

    # Property should now be OCCUPIED
    prop_after = client.get(f"/api/v1/properties/{prop['id']}", headers=admin_headers).json()
    assert prop_after["status"] == "OCCUPIED"
    assert prop_after["active_lease"]["tenant_name"] == "Alice Smith"

    # Second ACTIVE lease on same property must fail with 409
    conflict = client.post(
        "/api/v1/leases",
        headers=admin_headers,
        json={
            "property_id": prop["id"],
            "tenant_id": t2["id"],
            "start_date": start,
            "end_date": end,
            "monthly_rent": 3000.0,
            "due_day_of_month": 1,
            "deposit_paid": 6000.0,
        },
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "ACTIVE_LEASE_CONFLICT"

    # End lease -> property becomes AVAILABLE again
    end_res = client.post(f"/api/v1/leases/{lease_id}/end", headers=admin_headers)
    assert end_res.status_code == 200
    assert end_res.json()["status"] == "ENDED"

    prop_final = client.get(f"/api/v1/properties/{prop['id']}", headers=admin_headers).json()
    assert prop_final["status"] == "AVAILABLE"
