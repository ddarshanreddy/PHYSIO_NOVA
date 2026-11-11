"""Appointments, notifications, analytics and AI-endpoint integration tests
(converted from tmp_smoke_apps.py).

These tests are ORDER-DEPENDENT by design: they follow one clinical booking
lifecycle (setup -> availability -> booking -> lists -> notifications ->
status transitions -> analytics), exactly as the original single-session smoke
script did. The module-scoped ``flow`` fixture carries state between them.
"""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import httpx
import pytest
import pytest_asyncio

from app.core.config import settings
from tests.conftest import engine_reachable, login

DAY = "2026-12-01"


@pytest_asyncio.fixture(scope="module")
async def flow(seeded_db, make_client) -> SimpleNamespace:
    """Accounts + verification + doctor-patient assignment.

    Populates the shared namespace later tests read from.
    """
    suffix = uuid.uuid4().hex[:6]
    ns = SimpleNamespace(
        suffix=suffix,
        day=DAY,
        admin=await make_client(),
        doctor=await make_client(),
        patient=await make_client(),
        doctor_email=f"doc.{suffix}@example.com",
        patient_email=f"pat.{suffix}@example.com",
        patient_id=None,
        doctor_id=None,
        appointment_id=None,
    )

    r = await login(ns.admin, settings.SEED_ADMIN_EMAIL, settings.SEED_ADMIN_PASSWORD)
    assert r.status_code == 200, r.text

    r = await ns.doctor.post(
        "/api/v1/auth/register/doctor",
        json={
            "fullName": "Doc Apps",
            "email": ns.doctor_email,
            "password": "DoctorPass123!",
            "qualification": "DPT",
            "registrationNumber": f"PT-{suffix}-001",
            "specialization": "Ortho",
            "experienceYears": 5,
            "disclaimerAccepted": True,
        },
    )
    assert r.status_code == 201, r.text

    r = await ns.patient.post(
        "/api/v1/auth/register/patient",
        json={
            "fullName": "Pat Apps",
            "email": ns.patient_email,
            "password": "PatientPass123!",
            "disclaimerAccepted": True,
        },
    )
    assert r.status_code == 201, r.text
    ns.patient_id = r.json()["data"]["user"]["id"]

    # Admin approves the new doctor so the account can authenticate.
    r = await ns.admin.get(
        "/api/v1/admin/doctors/pending", params={"page_size": 50}
    )
    assert r.status_code == 200, r.text
    pending = [
        d
        for d in r.json()["data"]["items"]
        if d["email"] == ns.doctor_email
    ]
    assert len(pending) == 1, r.text

    r = await ns.admin.post(
        f"/api/v1/admin/doctors/{pending[0]['id']}/verify",
        json={"approved": True, "notes": "ok"},
    )
    assert r.status_code == 200, r.text

    r = await login(ns.doctor, ns.doctor_email, "DoctorPass123!")
    assert r.status_code == 200, r.text
    ns.doctor_id = r.json()["data"]["user"]["id"]

    r = await login(ns.patient, ns.patient_email, "PatientPass123!")
    assert r.status_code == 200, r.text

    # Bookings are only possible once the doctor is linked to the patient.
    r = await ns.doctor.post(
        f"/api/v1/doctors/patients/{ns.patient_id}/assignments", json={}
    )
    assert r.status_code == 201, r.text

    return ns


async def test_setup_gave_doctor_an_assignable_patient(flow: SimpleNamespace):
    r = await flow.doctor.get("/api/v1/doctors/patients")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["total"] >= 1, r.text


async def test_availability_slots(flow: SimpleNamespace):
    r = await flow.patient.get(
        f"/api/v1/appointments/availability?doctorId={flow.doctor_id}&date={flow.day}"
    )
    assert r.status_code == 200, r.text
    assert len(r.json()["data"]["slots"]) == 16, r.text

    r = await flow.patient.get(
        f"/api/v1/appointments/availability?doctorId={flow.doctor_id}&date=bogus"
    )
    assert r.status_code == 422, r.status_code

    r = await flow.patient.get(
        f"/api/v1/appointments/availability?doctorId={uuid.uuid4()}&date={flow.day}"
    )
    assert r.status_code == 404, r.status_code


async def test_patient_requests_appointment(flow: SimpleNamespace, make_client):
    dt = f"{flow.day}T10:00:00Z"
    r = await flow.patient.post(
        "/api/v1/appointments",
        json={
            "doctorId": flow.doctor_id,
            "dateTime": dt,
            "type": "Virtual Telehealth",
            "notes": "checkup",
        },
    )
    assert r.status_code == 201, r.text
    appt = r.json()["data"]["appointment"]
    assert appt["doctorName"] == "Doc Apps", appt
    flow.appointment_id = appt["id"]

    # The same slot cannot be booked twice.
    r = await flow.doctor.post(
        "/api/v1/appointments",
        json={
            "patientId": flow.patient_id,
            "dateTime": dt,
            "type": "Follow-up Review",
        },
    )
    assert r.status_code == 409, f"{r.status_code} {r.text}"

    # Appointment types are a closed enum.
    r = await flow.doctor.post(
        "/api/v1/appointments",
        json={
            "patientId": flow.patient_id,
            "dateTime": f"{flow.day}T11:00:00Z",
            "type": "Rocket Surgery",
        },
    )
    assert r.status_code == 422, r.status_code

    # A patient the doctor is not assigned to cannot book.
    other = await make_client()
    r = await other.post(
        "/api/v1/auth/register/patient",
        json={
            "fullName": "Other Pat",
            "email": f"other.{flow.suffix}@example.com",
            "password": "PatientPass123!",
            "disclaimerAccepted": True,
        },
    )
    assert r.status_code == 201, r.text
    r = await login(other, f"other.{flow.suffix}@example.com", "PatientPass123!")
    assert r.status_code == 200, r.text
    r = await other.post(
        "/api/v1/appointments",
        json={
            "doctorId": flow.doctor_id,
            "dateTime": f"{flow.day}T13:00:00Z",
            "type": "Follow-up Review",
        },
    )
    assert r.status_code == 403, f"{r.status_code} {r.text}"

    # The booked slot has been removed from availability.
    r = await flow.patient.get(
        f"/api/v1/appointments/availability?doctorId={flow.doctor_id}&date={flow.day}"
    )
    assert len(r.json()["data"]["slots"]) == 15, r.text


async def test_appointment_list_and_filters(flow: SimpleNamespace):
    r = await flow.patient.get("/api/v1/appointments")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.doctor.get("/api/v1/appointments")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.patient.get(
        "/api/v1/appointments", params={"status": "Scheduled"}
    )
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.patient.get(
        "/api/v1/appointments", params={"from": flow.day, "to": flow.day}
    )
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.patient.get(
        "/api/v1/appointments", params={"status": "Bogus"}
    )
    assert r.status_code == 422, r.status_code


async def test_doctor_notifications(flow: SimpleNamespace):
    """The doctor has the verification notice plus the booking request, and
    the read/unread lifecycle behaves (other users are locked out)."""
    r = await flow.doctor.get("/api/v1/notifications")
    assert r.status_code == 200, r.text
    items = r.json()["data"]["items"]
    total = r.json()["data"]["total"]
    assert total >= 1 and total == len(items), r.text

    appt_notes = [n for n in items if n["type"] == "appointment_scheduled"]
    assert len(appt_notes) == 1, items
    assert any(
        n["type"] == "doctor_verification_status" for n in items
    ), items

    note = appt_notes[0]
    assert note["type"] == "appointment_scheduled", note

    r = await flow.doctor.get("/api/v1/notifications", params={"unread": True})
    assert r.json()["data"]["total"] == total, r.text

    r = await flow.doctor.patch(
        f"/api/v1/notifications/{note['id']}/read", json={"read": True}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["notification"]["isRead"] is True, r.text

    # Marking read twice is a no-op, not an error.
    r = await flow.doctor.patch(
        f"/api/v1/notifications/{note['id']}/read", json={"read": True}
    )
    assert r.status_code == 200, r.status_code

    # Users cannot touch each other's notifications.
    r = await flow.patient.patch(
        f"/api/v1/notifications/{note['id']}/read", json={"read": True}
    )
    assert r.status_code == 403, r.status_code

    r = await flow.patient.patch(
        "/api/v1/notifications/not-a-uuid/read", json={"read": True}
    )
    assert r.status_code == 404, r.status_code

    r = await flow.doctor.get("/api/v1/notifications", params={"unread": True})
    assert r.json()["data"]["total"] == 1, r.text

    for n in r.json()["data"]["items"]:
        r = await flow.doctor.patch(
            f"/api/v1/notifications/{n['id']}/read", json={"read": True}
        )
        assert r.status_code == 200, r.status_code

    r = await flow.doctor.get("/api/v1/notifications", params={"unread": True})
    assert r.json()["data"]["total"] == 0, r.text


async def test_appointment_status_state_machine(flow: SimpleNamespace):
    aid = flow.appointment_id
    assert aid, "test_patient_requests_appointment must run first"

    # Patients cannot jump an appointment straight to Completed.
    r = await flow.patient.patch(
        f"/api/v1/appointments/{aid}", json={"status": "Completed"}
    )
    assert r.status_code == 409, f"{r.status_code} {r.text}"

    r = await flow.doctor.patch(
        f"/api/v1/appointments/{aid}", json={"status": "In Progress"}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["appointment"]["status"] == "In Progress", r.text

    # Only the doctor controls scheduling.
    r = await flow.patient.patch(
        f"/api/v1/appointments/{aid}", json={"dateTime": f"{flow.day}T12:00:00Z"}
    )
    assert r.status_code == 403, r.status_code

    r = await flow.doctor.patch(
        f"/api/v1/appointments/{aid}", json={"status": "Scheduled"}
    )
    assert r.status_code == 409, r.status_code

    r = await flow.doctor.patch(
        f"/api/v1/appointments/{aid}", json={"status": "Completed"}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["appointment"]["status"] == "Completed", r.text

    # Completed is terminal.
    r = await flow.doctor.patch(
        f"/api/v1/appointments/{aid}", json={"status": "Cancelled"}
    )
    assert r.status_code == 409, r.status_code

    # The patient is told about the change.
    r = await flow.patient.get("/api/v1/notifications")
    assert r.json()["data"]["total"] >= 1, r.text

    # Admins have a read-only view of every appointment.
    r = await flow.admin.get("/api/v1/appointments")
    assert r.json()["data"]["total"] == 1, r.text


async def test_patient_analytics_ranges(flow: SimpleNamespace):
    pid = flow.patient_id

    r = await flow.patient.get(f"/api/v1/analytics/patients/{pid}")
    assert r.status_code == 200, r.text

    r = await flow.patient.get(
        f"/api/v1/analytics/patients/{pid}/daily", params={"date": flow.day}
    )
    assert r.status_code == 200, r.text

    r = await flow.patient.get(
        f"/api/v1/analytics/patients/{pid}/weekly",
        params={"week_start": "2026-11-30"},
    )
    assert r.status_code == 200, r.status_code

    r = await flow.patient.get(
        f"/api/v1/analytics/patients/{pid}/monthly", params={"month": "2026-11"}
    )
    assert r.status_code == 200, r.status_code

    r = await flow.patient.get(
        f"/api/v1/analytics/patients/{pid}/daily", params={"date": "bogus"}
    )
    assert r.status_code == 422, r.status_code

    r = await flow.patient.get(
        f"/api/v1/analytics/patients/{pid}/monthly", params={"month": "bogus"}
    )
    assert r.status_code == 422, r.status_code


async def test_doctor_can_read_assigned_patient_analytics(flow: SimpleNamespace):
    r = await flow.doctor.get(f"/api/v1/analytics/patients/{flow.patient_id}")
    assert r.status_code == 200, f"{r.status_code} {r.text}"

    # Unknown patients are 404 (never 403 — avoids leaking existence).
    r = await flow.doctor.get(f"/api/v1/analytics/patients/{uuid.uuid4()}")
    assert r.status_code == 404, r.status_code


async def test_ai_endpoints_report_offline_engine(flow: SimpleNamespace):
    if engine_reachable():
        pytest.skip(
            "an AI engine is running; the offline contract is covered by "
            "tests/test_ai_engine_integration.py instead"
        )

    r = await flow.patient.get("/api/v1/ai/health")
    assert r.status_code == 200, r.text
    j = r.json()["data"]
    assert j["status"] in ("ready", "degraded", "offline"), j
    # The AI engine is not running in this environment.
    assert j["status"] == "offline", j

    ex_id = str(uuid.uuid4())

    # Analysis is validated before the engine is consulted.
    r = await flow.patient.post(
        "/api/v1/ai/analyze",
        data={"exerciseId": ex_id},
        files={"frame": ("x.jpg", b"\xff\xd8\xff" + b"0" * 32, "image/jpeg")},
    )
    assert r.status_code == 503, f"{r.status_code} {r.text}"

    r = await flow.patient.post("/api/v1/ai/analyze", data={"exerciseId": "bogus"})
    assert r.status_code == 422, r.status_code

    r = await flow.patient.post("/api/v1/ai/analyze", data={"exerciseId": ex_id})
    assert r.status_code == 422, r.status_code

    r = await flow.patient.post(
        "/api/v1/ai/analyze",
        data={"exerciseId": ex_id},
        files={"frame": ("x.gif", b"GIF89a" + b"0" * 32, "image/gif")},
    )
    assert r.status_code == 422, r.status_code
