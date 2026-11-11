"""Backend -> AI engine round trip (contract: backend/app/api/v1/ai.py §12).

The mirror image of ``test_ai_endpoints_report_offline_engine``: that test
asserts the offline contract and skips while an engine is up, this module
asserts the live contract and skips while none is reachable. Start the engine
first to make it run:

    # terminal 1
    cd ai-engine && .venv\\Scripts\\python.exe -m uvicorn api.app:app --port 8010
    # terminal 2
    cd backend && pytest tests/test_ai_engine_integration.py -v

What this proves end-to-end that nothing else does: the multipart frame really
crosses the process boundary, MediaPipe decodes it, the response the engine
sends is the flat ``AnalysisResult`` the backend forwards verbatim as
``resource("analysis", output)``, and the row lands in ``ai_analysis_records``.
"""

from __future__ import annotations

import base64
import uuid
from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.config import settings
from app.database.connection import session_scope
from app.models import AIAnalysisRecord
from tests.conftest import engine_reachable, login

# A genuine, decodable 64x64 JPEG (no person in frame). MediaPipe must be able
# to imdecode these bytes; the ``b"\xff\xd8\xff" + b"0" * 32`` stub the offline
# tests use would make the engine reject the request instead of analysing it.
FRAME_JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBQYFBAYGBQYHBwYIChAKCgkJChQODwwQFxQYGBcUFhYa"
    "HSUfGhsjHBYWICwgIyYnKSopGR8tMC0oMCUoKSj/2wBDAQcHBwoIChMKChMoGhYaKCgoKCgoKCgoK"
    "CgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCj/wAARCABAAEADASIAAhEBAx"
    "EB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQI"
    "DAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RF"
    "RkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKzt"
    "LW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQ"
    "EBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcR"
    "MiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVp"
    "jZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbH"
    "yMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwAooooAKKKKACiiigAoo"
    "ooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooA/9k="
)

pytestmark = pytest.mark.skipif(
    not engine_reachable(),
    reason="AI engine not running — start ai-engine on :8010 to exercise the round trip",
)


def analysis_of(resp) -> dict:
    """The engine body, as the backend envelopes it: {data: {analysis: {...}}}.

    ``resource("analysis", output)`` in ai.py nests the engine's (deliberately
    flat) AnalysisResult one level down — the same convention every other
    single-resource endpoint uses (data.user, data.exercise, data.session).
    """
    payload = resp.json()["data"]["analysis"]
    assert isinstance(payload, dict), type(payload)
    return payload


@pytest_asyncio.fixture(scope="module")
async def patient(seeded_db, make_client) -> SimpleNamespace:
    """A registered, logged-in patient plus a seeded exercise id to analyse."""
    client = await make_client()
    suffix = uuid.uuid4().hex[:6]
    email = f"pat.ai.{suffix}@example.com"

    r = await client.post(
        "/api/v1/auth/register/patient",
        json={
            "fullName": "Pat AI Integration",
            "email": email,
            "password": "PatientPass123!",
            "disclaimerAccepted": True,
        },
    )
    assert r.status_code == 201, r.text

    r = await login(client, email, "PatientPass123!")
    assert r.status_code == 200, r.text

    ns = SimpleNamespace(client=client, id=r.json()["data"]["user"]["id"], exercise_id=None)

    r = await client.get("/api/v1/exercises", params={"q": "chin"})
    assert r.status_code == 200, r.text
    items = r.json()["data"]["items"]
    assert items, "seeded exercise catalog is empty"
    ns.exercise_id = items[0]["id"]
    return ns


async def test_ai_health_reports_live_engine(patient: SimpleNamespace):
    r = await patient.client.get("/api/v1/ai/health")
    assert r.status_code == 200, r.text
    data = r.json()["data"]

    # "ready" additionally requires AI_MODEL_VERSION != "unset"; "degraded"
    # still proves the engine answered, which is all this probe claims.
    assert data["status"] in ("ready", "degraded"), data
    assert data["modelVersion"] == settings.AI_MODEL_VERSION, data


async def test_analyze_round_trip_returns_flat_analysis_result(patient: SimpleNamespace):
    r = await patient.client.post(
        "/api/v1/ai/analyze",
        data={"exerciseId": patient.exercise_id},
        files={"frame": ("frame.jpg", FRAME_JPEG, "image/jpeg")},
    )
    assert r.status_code == 200, f"{r.status_code} {r.text}"

    payload = analysis_of(r)

    # The engine body itself must be flat — no {"result": ...} wrapper — or it
    # would surface as data.analysis.result to the frontend.
    assert "result" not in payload, payload.keys()
    for key in (
        "exerciseId",
        "exerciseRecognized",
        "postureStatus",
        "movementPhase",
        "repetitionCount",
        "jointAngles",
        "overallAccuracy",
        "feedback",
        "thresholdsValidated",
        "modelVersion",
    ):
        assert key in payload, f"missing {key}: {sorted(payload)}"

    assert payload["thresholdsValidated"] is False, payload
    # exercises/id_map.json ships empty (backend UUIDs are per-database), so
    # the engine cannot identify a backend exercise id until it is populated.
    assert payload["exerciseRecognized"] is False, payload
    # Blank frame => no person => the documented three-valued answer, never INCORRECT.
    assert payload["postureStatus"] == "UNCERTAIN", payload
    assert isinstance(payload["feedback"], list) and payload["feedback"], payload


async def test_analyze_persists_an_ai_analysis_record(patient: SimpleNamespace):
    r = await patient.client.post(
        "/api/v1/ai/analyze",
        data={"exerciseId": patient.exercise_id},
        files={"frame": ("frame.jpg", FRAME_JPEG, "image/jpeg")},
    )
    assert r.status_code == 200, f"{r.status_code} {r.text}"
    payload = analysis_of(r)

    async with session_scope() as db:
        rec = await db.scalar(
            select(AIAnalysisRecord)
            .where(AIAnalysisRecord.patient_id == patient.id)
            .order_by(AIAnalysisRecord.created_at.desc())
        )
    assert rec is not None, "no ai_analysis_records row was written"
    assert rec.model_version == settings.AI_MODEL_VERSION, rec.model_version
    assert rec.output["postureStatus"] == payload["postureStatus"]
    assert rec.input_meta["frameCount"] == 1, rec.input_meta
    assert rec.duration_ms >= 0


async def test_analyze_rejects_an_unreadable_frame(patient: SimpleNamespace):
    """Validation still wins over the engine: a non-image never reaches MediaPipe."""
    r = await patient.client.post(
        "/api/v1/ai/analyze",
        data={"exerciseId": patient.exercise_id},
        files={"frame": ("frame.jpg", b"definitely not an image", "image/jpeg")},
    )
    assert r.status_code == 422, f"{r.status_code} {r.text}"
