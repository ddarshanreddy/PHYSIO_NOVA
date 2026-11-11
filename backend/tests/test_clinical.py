"""Full clinical workflow integration tests (converted from tmp_smoke_clinical.py).

Covers assignment -> prescription -> session -> report -> export -> feedback,
plus the exercise library, signed video files and the dashboards.

These tests are ORDER-DEPENDENT by design: they follow one patient's care
episode end-to-end, exactly as the original single-session smoke script did.
The module-scoped ``flow`` fixture carries state between them.
"""

from __future__ import annotations

from types import SimpleNamespace

import httpx
import pytest_asyncio

from app.core.config import settings
from tests.conftest import login

MP4_BYTES = (
    b"\x00\x00\x00\x20ftypisom\x00\x00\x02\x00isomiso2avc1mp41" + b"\0" * 64
)


@pytest_asyncio.fixture(scope="module")
async def flow(seeded_db, make_client) -> SimpleNamespace:
    """Two verified doctors, one assigned patient, and the seeded catalog."""
    ns = SimpleNamespace(
        admin=await make_client(),
        doctor=await make_client(),
        other_doctor=await make_client(),
        patient=await make_client(),
        patient_id=None,
        doctor_id=None,
        condition=None,
        exercise_id=None,
        exercise_id_2=None,
        new_exercise_id=None,
        prescription_id=None,
        session_id=None,
        report_id=None,
    )

    r = await login(ns.admin, settings.SEED_ADMIN_EMAIL, settings.SEED_ADMIN_PASSWORD)
    assert r.status_code == 200, r.text

    for email, client, name in (
        ("dr.one@example.com", ns.doctor, "Dr One"),
        ("dr.two@example.com", ns.other_doctor, "Dr Two"),
    ):
        r = await client.post(
            "/api/v1/auth/register/doctor",
            json={
                "fullName": name,
                "email": email,
                "password": "S3curePass!",
                "qualification": "DPT",
                "registrationNumber": f"PT-{email[:6]}-001",
                "specialization": "Ortho",
                "experienceYears": 5,
                "disclaimerAccepted": True,
            },
        )
        assert r.status_code == 201, r.text

    r = await ns.admin.get("/api/v1/admin/doctors/pending", params={"page_size": 50})
    assert r.status_code == 200, r.text
    pending = r.json()["data"]["items"]
    assert len(pending) == 2, pending
    for d in pending:
        rr = await ns.admin.post(
            f"/api/v1/admin/doctors/{d['id']}/verify",
            json={"approved": True, "notes": "ok"},
        )
        assert rr.status_code == 200, rr.text

    r = await ns.patient.post(
        "/api/v1/auth/register/patient",
        json={
            "fullName": "Sara Quinn",
            "email": "sara@example.com",
            "password": "S3curePass!",
            "age": 29,
            "gender": "Female",
            "emergencyContact": "Dan Quinn (Spouse) +1-555-0111",
            "disclaimerAccepted": True,
        },
    )
    assert r.status_code == 201, r.text
    ns.patient_id = r.json()["data"]["user"]["id"]

    r = await login(ns.doctor, "dr.one@example.com", "S3curePass!")
    assert r.status_code == 200, r.text
    ns.doctor_id = r.json()["data"]["user"]["id"]

    r = await login(ns.other_doctor, "dr.two@example.com", "S3curePass!")
    assert r.status_code == 200, r.text

    return ns


async def test_catalog_is_paginated_and_fully_seeded(flow: SimpleNamespace):
    r = await flow.patient.get(
        "/api/v1/conditions", params={"page": 1, "page_size": 5}
    )
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["total"] == 10, d
    assert len(d["items"]) == 5, d

    cond = d["items"][0]
    assert cond["bodyRegion"], cond
    assert "rehabGoals" in cond, cond
    assert cond["defaultExerciseName"], cond
    flow.condition = cond

    r = await flow.patient.get(f"/api/v1/conditions/{cond['id']}")
    assert r.status_code == 200, r.status_code

    r = await flow.patient.get(
        "/api/v1/conditions/11111111-1111-1111-1111-111111111111"
    )
    assert r.status_code == 404, r.status_code

    r = await flow.patient.get(
        "/api/v1/exercises", params={"body_region": cond["bodyRegion"]}
    )
    assert r.status_code == 200, r.text
    ex_items = r.json()["data"]["items"]
    assert len(ex_items) >= 1, r.text
    flow.exercise_id = ex_items[0]["id"]

    r = await flow.patient.get("/api/v1/exercises", params={"q": "chin"})
    assert r.status_code == 200, r.text


async def test_doctor_creates_exercise_and_uploads_video(flow: SimpleNamespace):
    cond = flow.condition
    assert cond, "test_catalog_is_paginated_and_fully_seeded must run first"

    r = await flow.doctor.post(
        "/api/v1/exercises",
        json={
            "title": "Scapular Retraction Drill",
            "bodyRegion": "Cervical Spine",
            "description": "Squeeze shoulder blades back and down.",
            "targetMuscles": ["Middle trapezius"],
            "targetReps": 12,
            "targetSets": 3,
            "targetDurationSeconds": 180,
            "difficulty": "Beginner",
            "postureGuidelines": ["Keep ribs down"],
            "commonMistakes": ["Shrugging"],
            "correctionPrompts": ["Pull shoulder blades back"],
            "conditionId": cond["id"],
        },
    )
    assert r.status_code == 201, r.text
    new_ex = r.json()["data"]["exercise"]
    flow.new_exercise_id = new_ex["id"]
    assert new_ex["conditionName"] == cond["name"], new_ex

    # Patients have read-only access to the library.
    r = await flow.patient.post(
        "/api/v1/exercises", json={"title": "Nope", "bodyRegion": "Knee"}
    )
    assert r.status_code == 403, r.status_code

    # Upload a demo clip for the new exercise.
    r = await flow.doctor.post(
        f"/api/v1/exercises/{flow.new_exercise_id}/videos",
        files={"file": ("demo.mp4", MP4_BYTES, "video/mp4")},
        data={"isPrimary": "true"},
    )
    assert r.status_code == 201, r.text
    vurl = r.json()["data"]["exercise"]["videoUrl"]
    assert vurl and "/api/v1/files/" in str(vurl), vurl

    # The signed URL round-trips the exact bytes, and forged tokens are rejected.
    token = vurl.split("/api/v1/files/")[1]
    r = await flow.patient.get(f"/api/v1/files/{token}")
    assert r.status_code == 200 and len(r.content) == len(MP4_BYTES), (
        r.status_code,
        len(r.content),
    )

    r = await flow.patient.get("/api/v1/files/bogus-token-value")
    assert r.status_code == 404, r.status_code

    # Non-video payloads are rejected before anything touches disk.
    r = await flow.doctor.post(
        f"/api/v1/exercises/{flow.new_exercise_id}/videos",
        files={"file": ("evil.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert r.status_code == 422, r.status_code


async def test_assignment_creates_a_prescription(flow: SimpleNamespace):
    cond = flow.condition
    assert cond and flow.new_exercise_id

    r = await flow.doctor.post(
        f"/api/v1/doctors/patients/{flow.patient_id}/assignments",
        json={
            "conditionId": cond["id"],
            "exerciseIds": [flow.exercise_id, flow.new_exercise_id],
            "notes": "Phase 1 - gentle ROM",
            "startDate": "2026-11-10",
            "frequencyPerWeek": 4,
            "durationWeeks": 6,
        },
    )
    assert r.status_code == 201, r.text
    a = r.json()["data"]["assignment"]
    assert a["isActive"] is True, a
    assert a["prescriptionId"], a
    flow.prescription_id = a["prescriptionId"]

    # A doctor with no assignment sees 404 (never a 403 that would confirm
    # the patient exists).
    r = await flow.other_doctor.get(
        f"/api/v1/doctors/patients/{flow.patient_id}"
    )
    assert r.status_code == 404, r.status_code

    r = await flow.doctor.get("/api/v1/doctors/patients")
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["total"] == 1, d
    p = d["items"][0]
    assert p["primaryCondition"] == cond["name"], p
    assert p["assignedDoctorName"] == "Dr One", p

    r = await flow.doctor.get(f"/api/v1/doctors/patients/{flow.patient_id}")
    assert r.status_code == 200, r.status_code


async def test_patient_context_endpoints(flow: SimpleNamespace):
    cond = flow.condition

    r = await flow.patient.get("/api/v1/patients/me")
    assert r.status_code == 200, r.text
    pm = r.json()["data"]["patient"]
    assert "recoveryMilestonePercent" in pm, pm
    assert pm["emergencyContact"], pm

    r = await flow.patient.get("/api/v1/patients/conditions")
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.patient.get("/api/v1/patients/exercises")
    assert r.json()["data"]["total"] == 2, r.text

    r = await flow.patient.get("/api/v1/patients/prescriptions")
    assert r.status_code == 200, r.text
    rx = r.json()["data"]
    assert rx["total"] == 1, rx

    rxp = rx["items"][0]
    flow.prescription_id = rxp["id"]
    assert rxp["patientName"] == "Sara Quinn", rxp
    assert rxp["doctorName"] == "Dr One", rxp
    assert rxp["conditionName"] == cond["name"], rxp
    assert len(rxp["exerciseList"]) == 2, rxp
    assert rxp["frequencyPerWeek"] == 4, rxp
    assert rxp["status"] == "Active", rxp


async def test_session_lifecycle_generates_report(flow: SimpleNamespace):
    assert flow.exercise_id and flow.prescription_id

    r = await flow.patient.post(
        "/api/v1/sessions",
        json={"exerciseId": flow.exercise_id, "prescriptionId": flow.prescription_id},
    )
    assert r.status_code == 201, r.text
    sess = r.json()["data"]["session"]
    flow.session_id = sess["id"]
    assert sess["status"] == "in_progress", sess
    assert sess["repsTarget"] == 3, sess  # target taken from the prescription

    # Only the patient performing the exercise may complete it.
    r = await flow.doctor.post(
        f"/api/v1/sessions/{flow.session_id}/complete", json={"repsCompleted": 5}
    )
    assert r.status_code == 403, r.status_code

    r = await flow.patient.post(
        f"/api/v1/sessions/{flow.session_id}/complete",
        json={
            "repsCompleted": 12,
            "accuracyScore": 91.5,
            "durationSeconds": 184,
            "postureStabilityScore": 88,
            "rangeOfMotionMin": 42.1,
            "rangeOfMotionMax": 78.4,
            "feedbackEvents": ["Shoulders elevated — corrected"],
            "status": "completed",
        },
    )
    assert r.status_code == 200, r.text
    sp = r.json()["data"]
    assert sp["session"]["status"] == "completed", sp
    assert "report" in sp["session"], sp

    report = sp["session"]["report"]
    flow.report_id = report["id"]
    # 12 reported reps, one flagged as a correction -> 11 correct / 1 incorrect.
    assert report["correctReps"] == 11, report
    assert report["incorrectReps"] == 1, report
    assert len(report["aiInsights"]) >= 2, report
    # No reference ROM supplied -> achievement cannot be computed.
    assert report["romAchievementPercent"] is None, report

    # A session can only be completed once.
    r = await flow.patient.post(
        f"/api/v1/sessions/{flow.session_id}/complete",
        json={"repsCompleted": 5, "status": "completed"},
    )
    assert r.status_code == 409, r.status_code

    r = await flow.doctor.get(f"/api/v1/patients/{flow.patient_id}/sessions")
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.other_doctor.get(
        f"/api/v1/patients/{flow.patient_id}/sessions"
    )
    assert r.status_code == 403, r.status_code


async def test_reports_visibility_and_export(flow: SimpleNamespace):
    assert flow.report_id

    r = await flow.doctor.get("/api/v1/reports")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.patient.get("/api/v1/reports")
    assert r.json()["data"]["total"] == 1, r.text

    r = await flow.other_doctor.get("/api/v1/reports")
    assert r.json()["data"]["total"] == 0, r.text

    r = await flow.patient.get(f"/api/v1/reports/{flow.report_id}")
    assert r.status_code == 200, r.status_code

    r = await flow.patient.get(
        f"/api/v1/reports/{flow.report_id}/export", params={"format": "pdf"}
    )
    assert r.status_code == 200, r.status_code
    assert r.headers["content-type"] == "application/pdf", r.headers
    assert "attachment" in r.headers.get("content-disposition", ""), r.headers
    assert r.content[:4] == b"%PDF", r.content[:8]

    r = await flow.patient.get(
        f"/api/v1/reports/{flow.report_id}/export", params={"format": "csv"}
    )
    assert r.status_code == 200, r.status_code
    assert "attachment" in r.headers.get("content-disposition", ""), r.headers


async def test_report_signoff_and_feedback(flow: SimpleNamespace):
    assert flow.report_id

    # Sign-off is a clinician action.
    r = await flow.patient.post(f"/api/v1/reports/{flow.report_id}/signoff")
    assert r.status_code == 403, r.status_code

    r = await flow.doctor.post(f"/api/v1/reports/{flow.report_id}/signoff")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["report"]["therapistSignOff"] is True, r.text

    r = await flow.doctor.post(f"/api/v1/reports/{flow.report_id}/signoff")
    assert r.status_code == 409, r.status_code

    r = await flow.doctor.post(
        f"/api/v1/reports/{flow.report_id}/feedback",
        json={"notes": "Great form — progress to the next level."},
    )
    assert r.status_code == 201, r.text

    r = await flow.patient.get(f"/api/v1/reports/{flow.report_id}")
    assert r.status_code == 200, r.text
    doctor_notes = r.json()["data"]["report"].get("doctorNotes") or ""
    assert "Great form" in doctor_notes, doctor_notes


async def test_dashboards(flow: SimpleNamespace):
    cond = flow.condition

    r = await flow.doctor.get("/api/v1/doctors/dashboard")
    assert r.status_code == 200, r.text
    ad = r.json()["data"]["analytics"]
    assert ad["totalPatients"] == 1, ad
    assert ad["pendingReports"] == 0, ad  # the report was signed off
    assert "completionTrend" in ad, ad
    assert "conditionDistribution" in ad, ad
    assert ad["conditionDistribution"][0]["name"] == cond["name"], ad

    r = await flow.patient.get("/api/v1/patients/dashboard")
    assert r.status_code == 200, r.text
    pa = r.json()["data"]["analytics"]
    assert pa["totalSessionsCompleted"] == 1, pa
    assert pa["averageAccuracy"] == 91.5, pa
    assert pa["recoveryProgressPercent"] == 100.0, pa
    assert len(pa["weeklyProgress"]) == 7, pa


async def test_rbac_odds_and_ends(flow: SimpleNamespace):
    assert flow.exercise_id

    r = await flow.patient.get("/api/v1/doctors/me")
    assert r.status_code == 403, r.status_code

    r = await flow.patient.get(
        "/api/v1/sessions/11111111-1111-1111-1111-111111111111"
    )
    assert r.status_code == 404, r.status_code

    r = await flow.patient.post(
        "/api/v1/sessions", json={"exerciseId": "not-a-uuid"}
    )
    assert r.status_code == 404, r.status_code

    # Doctors never track their own sessions.
    r = await flow.doctor.post(
        "/api/v1/sessions", json={"exerciseId": flow.exercise_id}
    )
    assert r.status_code == 403, r.status_code
