"""PHYSIO_NOVA AI engine — runtime configuration.

Mirrors the backend's `app/core/config.py` conventions: pydantic-settings, an
`.env` file next to the package root, CASE-SENSITIVE keys, and no secrets stored
in the repository.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Literal, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENGINE_ROOT = Path(__file__).resolve().parent.parent

PoseVariant = Literal["lite", "full", "heavy"]


class Settings(BaseSettings):
    """Every field is settable through an environment variable of the same name."""

    model_config = SettingsConfigDict(
        env_file=ENGINE_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Application ---------------------------------------------------------
    PROJECT_NAME: str = "PHYSIO_NOVA AI Engine"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # The backend's default AI_ENGINE_URL is http://localhost:8010 — keep them in sync.
    HOST: str = "127.0.0.1"
    PORT: int = 8010

    # Reported by GET /health. The backend only reports `ready` when ITS OWN
    # AI_MODEL_VERSION setting is not "unset" — set both to the same string.
    MODEL_VERSION: str = "pose-landmarker-full-0.1.0"

    # --- Pose estimation -----------------------------------------------------
    # MODEL_PATH is a DIRECTORY (kept for compatibility with the original
    # ai-engine/.env.example); POSE_MODEL_PATH may override the full file path.
    MODEL_PATH: Path = ENGINE_ROOT / "models"
    POSE_MODEL_PATH: Optional[Path] = None
    POSE_MODEL_VARIANT: PoseVariant = "full"  # lite 5.5 MB | full 9 MB | heavy 29 MB

    # Download the official Google model bundle on first use. This is a published
    # model asset (not a dataset, not a fabricated weight file) and is git-ignored.
    POSE_AUTO_DOWNLOAD: bool = True

    # Landmark detection gates (MediaPipe PoseLandmarker options).
    CONFIDENCE_THRESHOLD: float = Field(
        default=0.7, ge=0.0, le=1.0,
        description="Minimum landmark visibility before a point is trusted for analysis.",
    )
    POSE_DETECTION_CONFIDENCE: float = Field(default=0.5, ge=0.0, le=1.0)
    POSE_PRESENCE_CONFIDENCE: float = Field(default=0.5, ge=0.0, le=1.0)
    POSE_TRACKING_CONFIDENCE: float = Field(default=0.5, ge=0.0, le=1.0)

    INFERENCE_DEVICE: str = "cpu"          # cpu | cuda (cuda reserved — torch not installed)
    ENABLE_GPU_ACCELERATION: bool = False  # informational only, see requirements.txt

    # --- Exercise catalog ----------------------------------------------------
    CATALOG_DIR: Path = ENGINE_ROOT / "exercises" / "catalog"
    # Optional backend-UUID -> engine-key map, filled after the backend is seeded.
    ID_MAP_PATH: Path = ENGINE_ROOT / "exercises" / "id_map.json"

    # --- Trained movement classifier (optional) ------------------------------
    # Directory (or bundle.json) produced by `python -m training`. When unset the
    # engine runs without motion classification — a normal state, not an error.
    MODEL_BUNDLE_PATH: Optional[Path] = None
    PKL_MODEL_PATH: Path = ENGINE_ROOT / "models" / "PHYSIONOVA_Model.pkl"

    # --- Analysis ------------------------------------------------------------
    # Angle deltas below this are treated as sensor noise when smoothing.
    SMOOTHING_ALPHA: float = Field(default=0.60, ge=0.0, le=1.0)
    # Degrees of slack around a threshold before a rule flips state. Prevents
    # flicker between CORRECT and INCORRECT on jittery landmarks.
    HYSTERESIS_DEG: float = Field(default=3.0, ge=0.0)
    # Posterior confidence below which an observation is reported UNCERTAIN.
    MIN_OVERALL_CONFIDENCE: float = Field(default=0.55, ge=0.0, le=1.0)

    # --- Session state -------------------------------------------------------
    # Rep counting is stateful; state is held in-process and evicted after this.
    SESSION_STATE_TTL_SECONDS: int = 1800
    SESSION_STATE_MAX_ENTRIES: int = 256

    # --- Service -------------------------------------------------------------
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    MAX_FRAME_BYTES: int = 10 * 1024 * 1024      # matches backend contract (10 MB)
    MAX_FRAMES_PER_REQUEST: int = 10             # matches backend MAX_FRAMES
    LOG_LEVEL: str = "INFO"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, value):
        if isinstance(value, str):
            return [
                origin.strip()
                for origin in value.strip("[]").replace('"', "").split(",")
                if origin.strip()
            ]
        return value

    @property
    def resolved_pose_model_path(self) -> Path:
        if self.POSE_MODEL_PATH:
            return Path(self.POSE_MODEL_PATH)
        return Path(self.MODEL_PATH) / f"pose_landmarker_{self.POSE_MODEL_VARIANT}.task"

    @property
    def model_asset_url(self) -> str:
        variant = self.POSE_MODEL_VARIANT
        return (
            "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
            f"pose_landmarker_{variant}/float16/latest/pose_landmarker_{variant}.task"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
