"""Shared fixtures for the AI engine test suite.

The suite runs **without** MediaPipe inference wherever possible: posture,
phase, repetition and the HTTP contract are all exercised from synthetic
landmark sets whose angles are hand-verified. Pose estimation itself is covered
by one integration test marked ``slow`` that uses a real blank frame, because
"no pose detected" is the honest expected answer for a blank image.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

import pytest

from core.config import Settings, get_settings
from exercises.registry import load_registry
from inference.engine import AnalysisEngine
from schemas.landmarks import LandmarkPoint, PoseFrame, landmark_index

# name -> (x, y, z, visibility)
CoordSet = Dict[str, Tuple[float, float, float, float]]

# Label subset used by the synthetic fixture dataset shared by the
# preprocessing and training suites. Four classes keep generation fast while
# still exercising a multi-class split.
FIXTURE_LABELS = ["chin_tucks", "wall_angels", "pelvic_tilts", "ankle_alphabet"]


def pose_frame(coords: CoordSet, frame_index: int = 0, detected: bool = True) -> PoseFrame:
    """Build a PoseFrame from explicit coordinates."""
    points = [
        LandmarkPoint(
            name=name,
            x=values[0],
            y=values[1],
            z=values[2],
            visibility=values[3],
            index=landmark_index(name),
        )
        for name, values in coords.items()
    ]
    return PoseFrame(
        detected=detected,
        landmarks=points if detected else [],
        image_width=640,
        image_height=480,
        frame_index=frame_index,
    )


# --- chin tuck geometry --------------------------------------------------------
# shoulder at (0.5, 0.4), hip at (0.5, 0.8); the ear is placed so that
# angle(ear, shoulder, hip) lands exactly on the intended cervical_alignment
# value. Verified: 170.0 / 179.0 / 150.0 degrees.

def _chin(ear: Tuple[float, float, float]) -> CoordSet:
    nose = (ear[0] + 0.12, ear[1] + 0.06, ear[2])
    return {
        "nose": (*nose, 0.95),
        "left_ear": (*ear, 0.95),
        "right_ear": (ear[0] - 0.10, ear[1] + 0.014, ear[2], 0.95),
        "left_eye": (ear[0] + 0.03, ear[1] + 0.024, ear[2], 0.95),
        "right_eye": (ear[0] - 0.07, ear[1] + 0.034, ear[2], 0.95),
        "left_shoulder": (0.5, 0.4, 0.0, 0.95),
        "right_shoulder": (0.44, 0.42, 0.0, 0.95),
        "left_hip": (0.5, 0.8, 0.0, 0.95),
    }


CHIN_NEUTRAL = _chin((0.5695, 0.006, 0.0))     # cervical_alignment == 170.0
CHIN_RETRACTED = _chin((0.507, 0.0001, 0.0))   # cervical_alignment == 179.0
CHIN_FORWARD = _chin((0.7, 0.0536, 0.0))       # cervical_alignment == 150.0


@pytest.fixture(scope="session")
def engine_settings() -> Settings:
    return get_settings()


@pytest.fixture(scope="session")
def catalog():
    return load_registry()


@pytest.fixture(scope="session")
def chin_tucks(catalog):
    definition = catalog.get("chin_tucks")
    assert definition is not None
    return definition


@pytest.fixture(scope="session")
def engine(engine_settings) -> AnalysisEngine:
    """Engine with the real catalog and, when a test needs it, a real pose model.

    Session-scoped because creating a `PoseLandmarker` costs ~4 s; the model is
    loaded at most once for the whole suite.
    """
    instance = AnalysisEngine(settings=engine_settings)
    yield instance
    instance.close()


@pytest.fixture(scope="session")
def direct_engine() -> AnalysisEngine:
    """Engine with smoothing disabled, for deterministic multi-frame streams."""
    instance = AnalysisEngine(settings=Settings(SMOOTHING_ALPHA=1.0))
    yield instance
    instance.close()


@pytest.fixture(scope="session")
def client(engine):
    """TestClient sharing the session engine (and its loaded pose model)."""
    from fastapi.testclient import TestClient

    from api.app import create_app

    with TestClient(create_app(engine)) as test_client:
        yield test_client


# --- synthetic dataset (Stage 5 pipeline) ------------------------------------


@pytest.fixture(scope="session")
def fixture_root(tmp_path_factory) -> Path:
    """Small synthetic dataset, generated once for the whole session.

    Clearly non-clinical: see ``datasets/README.md``. Used by both the
    preprocessing and training suites so the two halves are tested against the
    same material.
    """
    from preprocessing.synthetic import make_synthetic_dataset

    root = tmp_path_factory.mktemp("fixture_dataset")
    make_synthetic_dataset(
        root,
        labels=FIXTURE_LABELS,
        subjects=8,
        clips_per_subject=4,
        frames=20,
        seed=11,
    )
    return root


@pytest.fixture(scope="session")
def fixture_manifest(fixture_root):
    from preprocessing.manifest import DatasetManifest

    return DatasetManifest.load(fixture_root / "manifest.json")


@pytest.fixture(scope="session")
def processed(fixture_root):
    """Run the full preprocessing pipeline once and share the result."""
    from preprocessing.pipeline import PipelineConfig, run_pipeline
    from preprocessing.split import SplitConfig

    return run_pipeline(PipelineConfig(root=fixture_root, split=SplitConfig(seed=3)))
