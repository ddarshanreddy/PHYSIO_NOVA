"""Request/response contracts for the AI inference service.

Wire format is camelCase to match `frontend/types/index.ts` and
`docs/api/frontend-api-contract.md` §12 — the backend forwards this payload
verbatim inside its own `{ success, data, timestamp }` envelope.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from schemas.landmarks import LandmarkPoint


class PostureStatus(str, enum.Enum):
    """Three-valued posture verdict.

    ``UNCERTAIN`` is mandatory: when landmarks are missing, occluded, or below
    the confidence threshold the engine must NOT claim the posture is wrong.
    """

    CORRECT = "CORRECT"
    INCORRECT = "INCORRECT"
    UNCERTAIN = "UNCERTAIN"


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# --- Telemetry -----------------------------------------------------------------


class JointAngle(BaseModel):
    """One measured angle, shaped exactly like contract §12."""

    joint: str = Field(description="Human-readable joint/segment name from the exercise config.")
    currentAngle: float = Field(description="Measured interior angle in degrees.")
    targetAngleMin: Optional[float] = None
    targetAngleMax: Optional[float] = None
    isOptimal: Optional[bool] = Field(
        default=None,
        description="None when no target exists for the current phase or landmarks were unreliable.",
    )
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    angleKey: Optional[str] = Field(default=None, description="Engine-internal angle identifier.")


class DetectedDeviation(BaseModel):
    """A single evaluated posture rule."""

    ruleId: str
    joint: str
    status: PostureStatus
    severity: Severity = Severity.MEDIUM
    message: str = Field(description="Corrective prompt shown to the patient.")
    measured: Optional[float] = None
    threshold: Optional[float] = None
    thresholdLow: Optional[float] = None
    thresholdHigh: Optional[float] = None
    phase: str = "any"


class MovementPhaseInfo(BaseModel):
    phase: str = Field(description="Phase key declared by the exercise config, or 'unknown'.")
    description: Optional[str] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


# --- Full analysis result ------------------------------------------------------


class AnalysisResult(BaseModel):
    """Structured output of one analysis pass (frame or landmark sequence)."""

    # Identity
    exerciseId: Optional[str] = Field(
        default=None, description="Backend exercise UUID as supplied by the caller."
    )
    exerciseKey: Optional[str] = Field(
        default=None, description="Stable engine-side catalog key, when resolved."
    )
    exerciseRecognized: bool = Field(
        default=False,
        description="False when the request could not be mapped to a catalog entry — "
                    "posture is then UNCERTAIN rather than guessed.",
    )
    detectedExercise: Optional[str] = Field(
        default=None,
        description="Recognition result; None when observed motion does not match any catalog signature.",
    )
    recognitionConfidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    pklPredictedExercise: Optional[str] = Field(
        default=None,
        description="Exercise class predicted by PHYSIONOVA_Model.pkl (14-class tabular classifier).",
    )
    pklConfidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    pklTopPredictions: List[Dict[str, Any]] = Field(default_factory=list)
    sessionId: Optional[str] = None

    # Observations
    landmarks: List[LandmarkPoint] = Field(default_factory=list)
    landmarkConfidence: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, description="Mean visibility of observed landmarks."
    )
    jointAngles: List[JointAngle] = Field(default_factory=list)
    movementPhase: MovementPhaseInfo = Field(
        default_factory=lambda: MovementPhaseInfo(phase="unknown")
    )

    # Verdict
    repetitionCount: int = Field(default=0, ge=0)
    incorrectRepetitionCount: int = Field(default=0, ge=0)
    totalRepetitionCount: int = Field(default=0, ge=0)
    postureStatus: PostureStatus = PostureStatus.UNCERTAIN
    deviations: List[DetectedDeviation] = Field(default_factory=list)
    correctionMessage: Optional[str] = Field(
        default=None, description="Highest-priority corrective prompt, if any."
    )
    feedback: List[str] = Field(
        default_factory=list,
        description="Contract §12 field — human-readable corrective messages.",
    )

    # Scores (never invented: None means 'no valid measurement')
    overallAccuracy: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    overallConfidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    # Provenance
    modelVersion: str
    processingLatencyMs: float = Field(default=0.0, ge=0.0)
    thresholdsValidated: bool = Field(
        default=False,
        description="False until a qualified physiotherapist signs off the configured thresholds.",
    )
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    warnings: List[str] = Field(default_factory=list)
    debugInfo: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Developer diagnostic telemetry: all 8 bilateral joint angles, FSM state, and rep-gating reason.",
    )

    # The backend stores this dict verbatim in `ai_analysis_records.output`.
    def to_backend_payload(self) -> Dict[str, Any]:
        """Subset the backend contract §12 requires (plus useful extras)."""
        return self.model_dump(mode="json", exclude_none=False)


# --- Requests ------------------------------------------------------------------


class AnalyzeFrameRequest(BaseModel):
    """JSON body for POST /api/v1/ai/analyze-frame (base64 image)."""

    imageBase64: str = Field(description="Base64-encoded JPEG/PNG frame, optionally data-URI prefixed.")
    exerciseId: Optional[str] = None
    exerciseKey: Optional[str] = Field(
        default=None, description="Stable catalog key; preferred over exerciseId for direct engine calls."
    )
    sessionId: Optional[str] = None
    frameIndex: int = 0
    timestampMs: Optional[int] = None


class LandmarkInput(BaseModel):
    """A landmark supplied by a trusted upstream caller (e.g. the WebSocket relay)."""

    name: str
    x: float = Field(ge=-2.0, le=2.0)
    y: float = Field(ge=-2.0, le=2.0)
    z: float = Field(default=0.0, ge=-5.0, le=5.0)
    visibility: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    @field_validator("name")
    @classmethod
    def _normalise_name(cls, value: str) -> str:
        return value.strip().lower()


class AnalyzeLandmarksRequest(BaseModel):
    """JSON body for POST /api/v1/ai/analyze-landmarks (skips pose estimation)."""

    landmarks: List[LandmarkInput] = Field(min_length=1, max_length=64)
    exerciseId: Optional[str] = None
    exerciseKey: Optional[str] = None
    sessionId: Optional[str] = None
    frameIndex: int = 0
    timestampMs: Optional[int] = None
    # Repetition state is keyed by sessionId so a caller can stream frames.
    maintainState: bool = True


class SessionAnalyzeRequest(BaseModel):
    """JSON body for POST /api/v1/ai/session/analyze (offline segment analysis)."""

    frames: List[AnalyzeFrameRequest] = Field(min_length=1, max_length=64)
    exerciseId: Optional[str] = None
    exerciseKey: Optional[str] = None
    sessionId: Optional[str] = None


# --- Envelope ------------------------------------------------------------------


class HealthResponse(BaseModel):
    """GET /health — probed by the backend's `_engine_health()`.

    The backend treats HTTP 200 as "engine reachable", then maps this body onto
    its own `{ status, modelVersion }` contract for `GET /api/v1/ai/health`.
    """

    status: Literal["ready", "degraded", "offline"]
    modelVersion: str
    engineVersion: str
    poseModelLoaded: bool = False
    poseModelPath: Optional[str] = None
    poseModelVariant: Optional[str] = None
    exerciseCount: int = 0
    uptimeSeconds: float = 0.0
    device: str = "cpu"
    detail: Optional[str] = None


# NOTE: analysis endpoints return a *flat* AnalysisResult — no wrapper object.
# backend/app/api/v1/ai.py does `output = resp.json()` and forwards `output`
# verbatim inside its own `{ success, data, timestamp }` envelope, so a wrapper
# here would show up as `data.result.*` on the frontend.


class ExerciseSummary(BaseModel):
    """GET /api/v1/ai/exercises — catalog entry exposed to callers."""

    key: str
    name: str
    condition: str
    bodyRegion: str
    backendConditionName: Optional[str] = None
    backendExerciseTitle: Optional[str] = None
    phases: List[str] = Field(default_factory=list)
    requiredLandmarks: List[str] = Field(default_factory=list)
    camera: Dict[str, Any] = Field(default_factory=dict)
    ruleCount: int = 0
    enabled: bool = True
    thresholdsValidated: bool = False


class ExerciseListResponse(BaseModel):
    exercises: List[ExerciseSummary]
    total: int


class ErrorResponse(BaseModel):
    """Uniform error body; HTTP status carries the semantics."""

    detail: str
    code: Optional[str] = None



