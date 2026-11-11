"""Admin / RBAC integration tests (converted from tmp_smoke_admin.py).

Covers seeding idempotency, the doctor verification workflow, system status,
user search and role-based access control on the admin surface.
"""

from __future__ import annotations

from types import SimpleNamespace

import httpx
import pytest_asyncio

from app.core.config import settings
from app.database.connection import session_scope
from app.seed import seed_all

DOCTOR = {
    "fullName": "Dr. Nadia Okafor, DPT",
    "email": "nadia.okafor@example.com",
    "password": "S3curePass!",
    "qualification": "Doctor of Physical Therapy",
    "registrationNumber": "PT-CA-551900",
    "specialization": "Sports Rehabilitation",
    "experienceYears": 6,
    "clinicName": "Bay Area Movement Clinic",
    "disclaimerAccepted": True,
}

PATIENT = {
    "fullName": "Tom Reyes",
    "email": "tom.reyes@example.com",
    "password": "S3curePass!",
    "age": 41,
    "disclaimerAccepted": True,
}


@pytest_asyncio.fixture(scope="module")
async def flow(seeded_db, make_client) -> SimpleNamespace:
    """Log in the seeded admin and register one doctor + one patient."""
    ns = SimpleNamespace(
        admin=await make_client(),
        doctor=await make_client(),
        patient=await make_client(),
        doctor_id=None,
    )

    r = await ns.admin.post(
        "/api/v1/auth/login",
        json={
            "email": settings.SEED_ADMIN_EMAIL,
            "password": settings.SEED_ADMIN_PASSWORD,
        },
    )
    assert r.status_code == 200, f"seeded admin login failed: {r.text}"

    r = await ns.doctor.post("/api/v1/auth/register/doctor", json=DOCTOR)
    assert r.status_code == 201, r.text

    r = await ns.patient.post("/api/v1/auth/register/patient", json=PATIENT)
    assert r.status_code == 201, r.text

    return ns


async def test_seed_is_idempotent(seeded_db):
    # The module fixture's own seed pass created the reference data...
    assert seeded_db["conditions_added"] == 10, seeded_db
    assert seeded_db["admin_email"] == settings.SEED_ADMIN_EMAIL

    # ...and running it again must add nothing.
    async with session_scope() as db:
        second = await seed_all(db)
    assert second["conditions_added"] == 0, second


async def test_system_status_counters(flow: SimpleNamespace):
    r = await flow.admin.get("/api/v1/admin/system-status")
    assert r.status_code == 200, r.text
    j = r.json()["data"]
    assert j["pendingDoctorVerifications"] == 1, j
    assert j["totalDoctors"] == 1, j
    assert j["totalPatients"] == 1, j
    assert j["databaseStatus"] == "Connected", j


async def test_pending_queue(flow: SimpleNamespace):
    r = await flow.admin.get("/api/v1/admin/doctors/pending")
    assert r.status_code == 200, r.text
    items = r.json()["data"]["items"]
    assert len(items) == 1, items
    assert items[0]["verificationStatus"] == "pending"
    assert items[0]["registrationNumber"] == "PT-CA-551900"
    flow.doctor_id = items[0]["id"]


async def test_users_list_and_search(flow: SimpleNamespace):
    r = await flow.admin.get(
        "/api/v1/admin/users", params={"page": 1, "page_size": 10}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["total"] == 3, r.json()["data"]

    r = await flow.admin.get("/api/v1/admin/users", params={"q": "okafor"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["total"] == 1, r.json()["data"]


async def test_rbac_patient_cannot_use_admin_endpoints(flow: SimpleNamespace):
    r = await flow.patient.get("/api/v1/admin/users")
    assert r.status_code == 403, r.status_code

    r = await flow.patient.get("/api/v1/admin/system-status")
    assert r.status_code == 403, r.status_code


async def test_verify_doctor_flow(flow: SimpleNamespace):
    assert flow.doctor_id, "test_pending_queue must run first"

    r = await flow.admin.post(
        f"/api/v1/admin/doctors/{flow.doctor_id}/verify",
        json={"approved": True, "notes": "License verified against state board."},
    )
    assert r.status_code == 200, r.text
    body = r.json()["data"]
    assert body["success"] is True, body
    assert "message" in body, body

    # An approved doctor can now authenticate.
    r = await flow.doctor.post(
        "/api/v1/auth/login",
        json={"email": DOCTOR["email"], "password": DOCTOR["password"]},
    )
    assert r.status_code == 200, r.text

    # The pending queue has drained.
    r = await flow.admin.get("/api/v1/admin/doctors/pending")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["total"] == 0, r.text

    # Verifying an unknown doctor is a 404, not a 500.
    r = await flow.admin.post(
        "/api/v1/admin/doctors/00000000-0000-0000-0000-000000000000/verify",
        json={"approved": True},
    )
    assert r.status_code == 404, r.status_code


async def test_admin_endpoints_require_authentication(client, make_client):
    anon = await make_client()

    r = await anon.get("/api/v1/admin/system-status")
    assert r.status_code == 401, r.status_code

    r = await anon.get("/api/v1/admin/doctors/pending")
    assert r.status_code == 401, r.status_code
