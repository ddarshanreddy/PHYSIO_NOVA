"""Exercise configuration schema.

A declarative, data-only description of one physiotherapy exercise: which
landmarks it needs, which angles define its phases, how repetitions are counted,
which posture rules apply, and what to say when a rule breaks.

Thresholds
----------
Every numeric band in the catalog ships as a **configurable placeholder** with
``validation.status = requires_clinical_validation``. The engine happily evaluates
them so the pipeline can be exercised end-to-end, but every response carries
``thresholdsValidated: false`` until a qualified physiotherapist signs them off.
No number in this file is a clinically validated range.
"""

from __future__ import annotations

from typing import List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, field_validator, model_validator

from schemas.responses import Severity

PLACEHOLDER_NOTE = "PLACEHOLDER — requires validation by a qualified physiotherapist."

ValidationStatus = Literal["requires_clinical_validation", "clinically_validated"]


# --- building blocks -------------------------------------------------------------


class ThresholdValidation(BaseModel):
    status: ValidationStatus = "requires_clinical_validation"
    validated_by: Optional[str] = None
    validated_at: Optional[str] = None
    note: str = PLACEHOLDER_NOTE

    @property
    def is_validated(self) -> bool:
        return self.status == "clinically_validated"


class AngleTarget(BaseModel):
    """An acceptable band for one angle during one or more phases."""

    phases: List[str] = Field(default_factory=lambda: ["any"])
    min: float
    max: float
    note: str = PLACEHOLDER_NOTE

    @model_validator(mode="after")
    def _check_band(self):
        if self.min > self.max:
            raise ValueError(f"target min ({self.min}) > max ({self.max})")
        return self

    def covers(self, phase: str) -> bool:
        return "any" in self.phases or phase in self.phases


class AngleSpec(BaseModel):
    """Three landmarks defining one measurable joint angle."""

    key: str = Field(description="Stable identifier used by rules and repetition logic.")
    joint: str = Field(description="Telemetry label surfaced as JointAngle.joint.")
    points: Tuple[str, str, str] = Field(
        description="3 landmark names; the middle one is the vertex."
    )
    description: str = ""
    targets: List[AngleTarget] = Field(default_factory=list)

    @field_validator("points")
    @classmethod
    def _three_points(cls, value):
        if len(value) != 3:
            raise ValueError("an angle needs exactly 3 landmarks (a-b-c, vertex b)")
        return value

    def target_for(self, phase: str) -> Optional[AngleTarget]:
        for target in self.targets:
            if target.covers(phase):
                return target
        return None


class DistanceSpec(BaseModel):
    """Two landmarks whose separation is used by a posture rule."""

    key: str
    joint: str
    points: Tuple[str, str]
    description: str = ""


class PhaseDefinition(BaseModel):
    key: str
    description: str
    # Band on the exercise's phase-signal angle that identifies this phase.
    min: Optional[float] = None
    max: Optional[float] = None

    @model_validator(mode="after")
    def _check_band(self):
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError(f"phase {self.key!r}: min > max")
        return self

    def contains(self, value: float, tolerance: float = 0.0) -> bool:
        if self.min is not None and value < self.min - tolerance:
            return False
        if self.max is not None and value > self.max + tolerance:
            return False
        return self.min is not None or self.max is not None


class RepetitionStrategy(BaseModel):
    """How one repetition starts and ends for this exercise."""

    mode: Literal["angle_oscillation", "distance_oscillation", "none"] = "none"
    signal_key: str = Field(
        default="", description="angle key (angle_oscillation) or distance key otherwise."
    )
    direction: Literal["increase", "decrease"] = "increase"
    # Extremes of the oscillation, in degrees (or distance units).
    rest_value: Optional[float] = None
    peak_value: Optional[float] = None
    # Required excursion between rest and peak before a rep may be counted.
    min_travel: float = Field(default=15.0, ge=0.0, description=PLACEHOLDER_NOTE)
    # Guards against jitter counting twice or swallowing a very slow rep.
    hysteresis: float = Field(default=4.0, ge=0.0, description=PLACEHOLDER_NOTE)
    min_duration_s: float = Field(default=0.6, ge=0.0, description=PLACEHOLDER_NOTE)
    max_duration_s: float = Field(default=20.0, ge=0.0, description=PLACEHOLDER_NOTE)

    @model_validator(mode="after")
    def _signal_required_when_counting(self):
        if self.mode != "none" and not self.signal_key:
            raise ValueError("signal_key is required when mode != 'none'")
        if self.min_duration_s > self.max_duration_s:
            raise ValueError("min_duration_s > max_duration_s")
        return self

    @property
    def counts_repetitions(self) -> bool:
        return self.mode != "none"


class PostureRule(BaseModel):
    """One evaluable posture criterion.

    Semantics:
      * inputs available and inside band  -> CORRECT
      * inputs available and outside band -> INCORRECT
      * inputs missing/low-confidence     -> UNCERTAIN  (never INCORRECT)
      * ``unobservable``                  -> UNCERTAIN, always (see below)

    ``unobservable`` exists because pose estimation genuinely cannot see some
    criteria (e.g. toe curling in a plantar-fasciitis towel curl — MediaPipe has
    no toe landmarks). Declaring that explicitly keeps the engine from claiming a
    CORRECT verdict it has no evidence for.
    """

    rule_id: str
    description: str
    joint: str
    kind: Literal["angle_range", "distance_range", "visibility", "unobservable"]
    angle_key: Optional[str] = None
    distance_key: Optional[str] = None
    phase: str = "any"
    min: Optional[float] = None
    max: Optional[float] = None
    severity: Severity = Severity.MEDIUM
    deviation_message: str = Field(
        description="Message shown when the rule is violated."
    )
    correction_message: str = Field(
        description="Actionable correction shown to the patient."
    )
    enabled: bool = True

    @model_validator(mode="after")
    def _check_shape(self):
        if self.kind == "unobservable":
            return self
        if self.kind == "angle_range" and not self.angle_key:
            raise ValueError(f"rule {self.rule_id!r}: angle_key required for angle_range")
        if self.kind == "distance_range" and not self.distance_key:
            raise ValueError(f"rule {self.rule_id!r}: distance_key required for distance_range")
        if self.kind in ("angle_range", "distance_range") and self.min is None and self.max is None:
            raise ValueError(f"rule {self.rule_id!r}: needs at least one of min/max")
        if (
            self.min is not None
            and self.max is not None
            and self.min > self.max
        ):
            raise ValueError(f"rule {self.rule_id!r}: min > max")
        return self


class CameraRequirement(BaseModel):
    position: Literal["frontal", "side_left", "side_right", "oblique", "overhead"] = "frontal"
    framing: str = "Full body visible from head to feet."
    min_person_height_ratio: float = Field(
        default=0.45, ge=0.05, le=1.0,
        description="Person must occupy at least this fraction of frame height, "
                    "otherwise the engine reports UNCERTAIN rather than guessing.",
    )
    notes: List[str] = Field(default_factory=list)


class ConfidenceRequirement(BaseModel):
    min_landmark_visibility: float = Field(default=0.6, ge=0.0, le=1.0, description=PLACEHOLDER_NOTE)
    min_overall: float = Field(default=0.55, ge=0.0, le=1.0, description=PLACEHOLDER_NOTE)
    note: str = PLACEHOLDER_NOTE


class SafetyConsiderations(BaseModel):
    stop_conditions: List[str] = Field(default_factory=list)
    precautions: List[str] = Field(default_factory=list)
    contraindications: List[str] = Field(default_factory=list)


class FeedbackMessages(BaseModel):
    correct: List[str] = Field(default_factory=list)
    uncertain: str = "We could not see you clearly — check that your full body is in frame."
    no_pose: str = "No person detected — step back so your whole body is visible."
    unsupported: str = (
        "This exercise is not yet configured for AI analysis; "
        "perform it as instructed without real-time feedback."
    )


# --- the exercise ---------------------------------------------------------------


class ExerciseDefinition(BaseModel):
    # Identity. ``key`` is the stable engine-side identifier: the backend's
    # Exercise.id is a database-generated UUID that changes per environment, so
    # the engine must never hardcode it (see exercises/id_map.json).
    key: str = Field(pattern=r"^[a-z0-9_]+$")
    name: str
    condition: str = Field(description="Condition category, e.g. 'Neck Pain'.")
    body_region: str
    backend_condition_name: Optional[str] = Field(
        default=None, description="Exact `Condition.name` value produced by backend/app/seed.py."
    )
    backend_exercise_title: Optional[str] = Field(
        default=None, description="Exact `Exercise.title` value produced by backend/app/seed.py."
    )
    description: str = ""

    # Perception requirements
    required_landmarks: List[str] = Field(min_length=1)
    optional_landmarks: List[str] = Field(default_factory=list)
    camera: CameraRequirement = Field(default_factory=CameraRequirement)

    # Movement model
    angles: List[AngleSpec] = Field(default_factory=list)
    distances: List[DistanceSpec] = Field(default_factory=list)
    phases: List[PhaseDefinition] = Field(min_length=1)
    phase_signal_angle: str = Field(
        description="Angle key used to decide which phase the subject is in."
    )
    repetition: RepetitionStrategy = Field(default_factory=RepetitionStrategy)

    # Judgement
    rules: List[PostureRule] = Field(default_factory=list)
    confidence: ConfidenceRequirement = Field(default_factory=ConfidenceRequirement)
    feedback: FeedbackMessages = Field(default_factory=FeedbackMessages)

    # Clinical metadata
    safety: SafetyConsiderations = Field(default_factory=SafetyConsiderations)
    validation: ThresholdValidation = Field(default_factory=ThresholdValidation)
    enabled: bool = True

    @model_validator(mode="after")
    def _wiring_must_resolve(self):
        # Landmark typos are the easiest mistake to make in a YAML catalog, so
        # every referenced name is checked against the topology at load time.
        from schemas.landmarks import is_valid_landmark

        def _check_names(names, context: str) -> None:
            bad = sorted({n for n in names if not is_valid_landmark(n)})
            if bad:
                raise ValueError(
                    f"{self.key!r}: {context} references unknown landmark(s) {bad} "
                    f"(see schemas.landmarks.POSE_LANDMARK_NAMES)"
                )

        _check_names(self.required_landmarks, "required_landmarks")
        _check_names(self.optional_landmarks, "optional_landmarks")
        for spec in self.angles:
            _check_names(spec.points, f"angle {spec.key!r}")
        for spec in self.distances:
            _check_names(spec.points, f"distance {spec.key!r}")

        angle_keys = {a.key for a in self.angles}
        distance_keys = {d.key for d in self.distances}

        if self.phase_signal_angle not in angle_keys:
            raise ValueError(
                f"{self.key!r}: phase_signal_angle {self.phase_signal_angle!r} "
                f"is not declared in angles {sorted(angle_keys)}"
            )
        for phase in self.phases:
            if phase.min is None and phase.max is None:
                raise ValueError(f"{self.key!r}: phase {phase.key!r} needs a min/max band")

        for rule in self.rules:
            if rule.angle_key and rule.angle_key not in angle_keys:
                raise ValueError(
                    f"{self.key!r}: rule {rule.rule_id!r} references unknown "
                    f"angle {rule.angle_key!r}"
                )
            if rule.distance_key and rule.distance_key not in distance_keys:
                raise ValueError(
                    f"{self.key!r}: rule {rule.rule_id!r} references unknown "
                    f"distance {rule.distance_key!r}"
                )

        rep = self.repetition
        if rep.mode == "angle_oscillation" and rep.signal_key not in angle_keys:
            raise ValueError(
                f"{self.key!r}: repetition signal_key {rep.signal_key!r} not in angles"
            )
        if rep.mode == "distance_oscillation" and rep.signal_key not in distance_keys:
            raise ValueError(
                f"{self.key!r}: repetition signal_key {rep.signal_key!r} not in distances"
            )
        return self

    @property
    def phase_keys(self) -> List[str]:
        return [p.key for p in self.phases]

    @property
    def thresholds_validated(self) -> bool:
        return self.validation.is_validated

    def angle(self, key: str) -> Optional[AngleSpec]:
        return next((a for a in self.angles if a.key == key), None)
