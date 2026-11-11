"""HTTP contract — especially `POST /analyze`, which is the exact call
`backend/app/api/v1/ai.py` makes."""

import base64
import os
import uuid

import numpy as np
import pytest

from api.routes import decode_base64_frame
from core.config import get_settings
from pose.landmarker import encode_frame

from conftest import CHIN_NEUTRAL

UUID_THAT_IS_NOT_IN_THE_CATALOG = str(uuid.uuid4())


def _jpeg() -> bytes:
    return encode_frame(np.zeros((480, 640, 3), dtype=np.uint8), ".jpg")


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


# --- health --------------------------------------------------------------------


def test_health_is_served_at_the_root_path_the_backend_probes(client):
    """`_engine_health()` GETs `AI_ENGINE_URL + /health` with a 2 s timeout."""
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ready", "degraded", "offline"}
    assert body["modelVersion"]
    assert body["engineVersion"]
    assert isinstance(body["poseModelLoaded"], bool)
    assert body["exerciseCount"] == 10
    assert body["device"] == "cpu"


def test_health_is_also_served_under_api_v1(client):
    assert client.get("/api/v1/ai/health").status_code == 200


def test_health_reports_degraded_when_the_catalog_failed(engine_settings):
    from api.app import create_app
    from exercises.registry import CatalogError, ExerciseRegistry
    from fastapi.testclient import TestClient
    from inference.engine import AnalysisEngine

    class BrokenRegistry(ExerciseRegistry):
        def load(self, directory=None):
            raise CatalogError("simulated catalog failure")

    degraded = AnalysisEngine(settings=engine_settings, registry=BrokenRegistry(engine_settings))
    try:
        with TestClient(create_app(degraded)) as client:
            body = client.get("/health").json()
        assert body["status"] == "degraded"
        assert body["exerciseCount"] == 0
        assert "simulated" in body["detail"]
    finally:
        degraded.close()


# --- catalog -------------------------------------------------------------------


def test_catalog_endpoint_lists_every_exercise(client):
    response = client.get("/api/v1/ai/exercises")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 10
    assert len(body["exercises"]) == 10
    for entry in body["exercises"]:
        assert entry["key"]
        assert entry["name"]
        assert entry["ruleCount"] > 0
        assert entry["thresholdsValidated"] is False


# --- POST /analyze (the backend's call) ---------------------------------------


def test_analyze_accepts_the_backend_multipart_shape(client):
    """`frames` + form `exerciseId`; response must be the *flat* AnalysisResult."""
    response = client.post(
        "/analyze",
        data={"exerciseId": UUID_THAT_IS_NOT_IN_THE_CATALOG},
        files=[("frames", (f"frame{i}.jpg", _jpeg(), "image/jpeg")) for i in range(3)],
    )
    assert response.status_code == 200
    body = response.json()
    # Flat, not wrapped: backend forwards resp.json() verbatim as `data`.
    assert "result" not in body
    assert body["exerciseRecognized"] is False
    assert body["postureStatus"] == "UNCERTAIN"
    assert isinstance(body["jointAngles"], list)
    assert isinstance(body["feedback"], list)
    assert body["overallAccuracy"] is None


def test_analyze_accepts_the_single_frame_alias(client):
    response = client.post(
        "/analyze",
        data={"exerciseId": UUID_THAT_IS_NOT_IN_THE_CATALOG},
        files=[("frame", ("frame.jpg", _jpeg(), "image/jpeg"))],
    )
    assert response.status_code == 200


def test_analyze_resolves_via_the_optional_exercise_key(client):
    """The backend sends only exerciseId; exerciseKey exists so direct callers
    (tests, scripts) are not blocked on id_map.json being populated."""
    response = client.post(
        "/analyze",
        data={
            "exerciseId": UUID_THAT_IS_NOT_IN_THE_CATALOG,
            "exerciseKey": "chin_tucks",
        },
        files=[("frames", ("frame.jpg", _jpeg(), "image/jpeg"))],
    )
    assert response.status_code == 200
    body = response.json()
    assert body["exerciseRecognized"] is True
    assert body["exerciseKey"] == "chin_tucks"
    assert body["detectedExercise"] == "Chin Tucks"
    # Blank frame: honest UNCERTAIN with camera guidance, not a posture verdict.
    assert body["postureStatus"] == "UNCERTAIN"
    assert any("No person detected" in w for w in body["warnings"])


def test_analyze_requires_at_least_one_frame(client):
    response = client.post(
        "/analyze", data={"exerciseId": UUID_THAT_IS_NOT_IN_THE_CATALOG}
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Provide 'frame' or 'frames'"


def test_analyze_rejects_more_than_ten_frames(client, engine_settings):
    limit = engine_settings.MAX_FRAMES_PER_REQUEST
    files = [("frames", (f"{i}.jpg", _jpeg(), "image/jpeg")) for i in range(limit + 1)]
    response = client.post(
        "/analyze", data={"exerciseId": UUID_THAT_IS_NOT_IN_THE_CATALOG}, files=files
    )
    assert response.status_code == 422
    assert response.json()["code"] == "too_many_frames"


def test_analyze_rejects_a_non_image_payload(client):
    response = client.post(
        "/analyze",
        data={"exerciseId": UUID_THAT_IS_NOT_IN_THE_CATALOG},
        files=[("frames", ("frame.jpg", b"this is not an image", "image/jpeg"))],
    )
    assert response.status_code == 422
    assert response.json()["code"] == "frame_undecodable"


def test_analyze_requires_exercise_id(client):
    response = client.post("/analyze", files=[("frames", ("f.jpg", _jpeg(), "image/jpeg"))])
    assert response.status_code == 422  # FastAPI validation, exerciseId is required


# --- JSON frame analysis -------------------------------------------------------


def test_analyze_frame_with_a_known_exercise_key(client):
    payload = {
        "imageBase64": _b64(_jpeg()),
        "exerciseKey": "chin_tucks",
        "sessionId": "33333333-3333-3333-3333-333333333333",
        "frameIndex": 0,
        "timestampMs": 1000,
    }
    response = client.post("/api/v1/ai/analyze-frame", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["exerciseRecognized"] is True
    assert body["postureStatus"] == "UNCERTAIN"  # blank frame, nobody in it
    assert any("No person detected" in w for w in body["warnings"])


def test_analyze_frame_accepts_a_data_uri(client):
    payload = {
        "imageBase64": f"data:image/jpeg;base64,{_b64(_jpeg())}",
        "exerciseKey": "chin_tucks",
    }
    assert client.post("/api/v1/ai/analyze-frame", json=payload).status_code == 200


def test_analyze_frame_rejects_invalid_base64(client):
    response = client.post(
        "/api/v1/ai/analyze-frame",
        json={"imageBase64": "!!!not base64!!!", "exerciseKey": "chin_tucks"},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "frame_undecodable"


def test_analyze_frame_rejects_an_oversized_frame(client):
    settings = get_settings()
    huge = base64.b64encode(os.urandom(settings.MAX_FRAME_BYTES + 1)).decode("ascii")
    response = client.post(
        "/api/v1/ai/analyze-frame",
        json={"imageBase64": huge, "exerciseKey": "chin_tucks"},
    )
    assert response.status_code == 413
    assert response.json()["code"] == "frame_too_large"


def test_analyze_frame_with_an_unknown_exercise_is_uncertain(client):
    response = client.post(
        "/api/v1/ai/analyze-frame",
        json={"imageBase64": _b64(_jpeg()), "exerciseId": "not-a-uuid"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["exerciseRecognized"] is False
    assert body["postureStatus"] == "UNCERTAIN"


def test_base64_helper_enforces_its_ceiling():
    import pytest as _pytest

    with _pytest.raises(OverflowError):
        decode_base64_frame(_b64(b"x" * 64), max_bytes=16)
    with _pytest.raises(ValueError):
        decode_base64_frame("", max_bytes=16)
    with _pytest.raises(ValueError):
        decode_base64_frame("!!!!", max_bytes=16)


# --- landmark analysis ---------------------------------------------------------


def test_analyze_landmarks_reports_a_verdict(client):
    landmarks = [
        {"name": name, "x": v[0], "y": v[1], "z": v[2], "visibility": v[3]}
        for name, v in CHIN_NEUTRAL.items()
    ]
    response = client.post(
        "/api/v1/ai/analyze-landmarks",
        json={"landmarks": landmarks, "exerciseKey": "chin_tucks"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["postureStatus"] == "CORRECT"
    assert body["movementPhase"]["phase"] == "neutral"
    assert body["overallAccuracy"] == 100.0


def test_analyze_landmarks_rejects_an_empty_list(client):
    response = client.post(
        "/api/v1/ai/analyze-landmarks", json={"landmarks": [], "exerciseKey": "chin_tucks"}
    )
    assert response.status_code == 422


# --- offline segment -----------------------------------------------------------


def test_session_analyze_returns_one_result_for_the_batch(client):
    # An offline segment goes through the frame endpoint; a blank frame is the
    # only honest input available without a real subject.
    payload = {
        "frames": [
            {"imageBase64": _b64(_jpeg()), "timestampMs": 0},
            {"imageBase64": _b64(_jpeg()), "timestampMs": 33},
        ],
        "exerciseKey": "chin_tucks",
        "sessionId": "44444444-4444-4444-4444-444444444444",
    }
    response = client.post("/api/v1/ai/session/analyze", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["repetitionCount"] == 0
    assert body["exerciseRecognized"] is True


def test_session_analyze_rejects_an_empty_segment(client):
    response = client.post(
        "/api/v1/ai/session/analyze", json={"frames": [], "exerciseKey": "chin_tucks"}
    )
    assert response.status_code == 422
