"""Tests for PHYSIONOVA_Model.pkl integration and posture-gated rep counting."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from analysis.repetition import RepetitionState, update_repetition
from api.app import create_app
from core.config import get_settings
from exercises.registry import load_registry
from inference.pkl_model_service import PKLModelService
from schemas.landmarks import LandmarkPoint, PoseFrame


def _sample_pose_frame() -> PoseFrame:
    coords = {
        "nose": (0.50, 0.20, 0.0),
        "left_ear": (0.52, 0.21, 0.0),
        "right_ear": (0.48, 0.21, 0.0),
        "left_shoulder": (0.55, 0.35, 0.0),
        "right_shoulder": (0.45, 0.35, 0.0),
        "left_elbow": (0.62, 0.48, 0.0),
        "right_elbow": (0.38, 0.48, 0.0),
        "left_wrist": (0.65, 0.60, 0.0),
        "right_wrist": (0.35, 0.60, 0.0),
        "left_index": (0.66, 0.63, 0.0),
        "right_index": (0.34, 0.63, 0.0),
        "left_hip": (0.54, 0.60, 0.0),
        "right_hip": (0.46, 0.60, 0.0),
        "left_knee": (0.55, 0.78, 0.0),
        "right_knee": (0.45, 0.78, 0.0),
        "left_ankle": (0.55, 0.94, 0.0),
        "right_ankle": (0.45, 0.94, 0.0),
        "left_foot_index": (0.57, 0.96, 0.0),
        "right_foot_index": (0.43, 0.96, 0.0),
    }
    landmarks = [
        LandmarkPoint(index=i, name=name, x=x, y=y, z=z, visibility=0.95)
        for i, (name, (x, y, z)) in enumerate(coords.items())
    ]
    return PoseFrame(detected=True, landmarks=landmarks, frame_index=0)


def test_pkl_model_loads_and_predicts():
    settings = get_settings()
    service = PKLModelService(settings.PKL_MODEL_PATH)
    assert Path(settings.PKL_MODEL_PATH).exists()
    assert service.load() is True

    info = service.info()
    assert info["loaded"] is True
    assert info["classCount"] == 14
    assert info["featureCount"] == 33

    pred = service.predict(_sample_pose_frame(), repetitions=3, posture_score=88.0)
    assert pred is not None
    assert pred.predicted_exercise in info["classes"]
    assert 0.0 <= pred.confidence <= 1.0
    assert pred.observable_features_count > 0


def test_model_info_endpoint():
    app = create_app()
    client = TestClient(app)
    resp = client.get("/api/v1/ai/model-info")
    assert resp.status_code == 200
    body = resp.json()
    assert body["loaded"] is True
    assert body["classCount"] == 14
    assert len(body["featureColumns"]) == 33


def test_posture_invalid_rep_counts_as_rejected():
    registry = load_registry()
    exercise = registry.get("straight_leg_raises")
    assert exercise is not None

    state = RepetitionState(exercise_key="straight_leg_raises")
    # Anchor at 92 deg, move down to 50 deg (armed) with posture_valid=False, return to 90 deg
    update_repetition(state, exercise, 92.0, 0, posture_valid=True)
    update_repetition(state, exercise, 50.0, 1000, posture_valid=False)
    update_repetition(state, exercise, 90.0, 2200, posture_valid=True)

    assert state.count == 0
    assert state.rejected == 1

    # Now perform a valid rep with posture_valid=True
    update_repetition(state, exercise, 92.0, 3000, posture_valid=True)
    update_repetition(state, exercise, 50.0, 4000, posture_valid=True)
    update_repetition(state, exercise, 90.0, 5200, posture_valid=True)

    assert state.count == 1
    assert state.rejected == 1
