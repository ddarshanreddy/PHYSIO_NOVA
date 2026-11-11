"""Module D — exercise recognition and movement phase detection.

Two distinct questions live here, and they must not be confused:

1. *Did we work out what exercise the subject is doing?* — Answered from the
   caller's declared ``exerciseId`` / ``exerciseKey`` plus the engine's
   ``id_map``. This is an **identity mapping, not motion classification**:
   no model has been trained to infer the exercise from pixels, so the engine
   never claims to have "recognised" a movement it observed. When the mapping
   fails the result is ``exerciseRecognized = false`` and an UNCERTAIN verdict.

2. *Where inside the exercise is the subject right now?* — Answered by finding
   which declared phase band the phase-signal angle falls into. Between bands is
   a genuine transition, reported as such rather than snapped to the nearest
   phase.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from exercises.registry import ExerciseRegistry
from exercises.schema import ExerciseDefinition
from features.angles import FrameFeatures
from schemas.responses import PostureStatus

__all__ = [
    "RecognitionOutcome",
    "recognize",
    "PhaseObservation",
    "detect_phase",
]

RECOGNITION_WARNING = (
    "Exercise recognition is identity-based (exerciseId/exerciseKey mapping), "
    "not motion classification; recognitionConfidence is therefore not reported."
)


@dataclass
class RecognitionOutcome:
    exercise: Optional[ExerciseDefinition]
    recognized: bool
    exercise_id: Optional[str] = None
    exercise_key: Optional[str] = None
    reason: str = ""


def recognize(
    registry: ExerciseRegistry,
    exercise_id: Optional[str] = None,
    exercise_key: Optional[str] = None,
) -> RecognitionOutcome:
    """Map caller input onto a catalog entry.

    Never guesses: an unresolved identifier produces ``recognized=False`` with a
    machine-readable reason so the caller can tell "unknown exercise" apart from
    "no exercise given".
    """
    if not exercise_id and not exercise_key:
        return RecognitionOutcome(
            exercise=None,
            recognized=False,
            reason="no_exercise_identifier_supplied",
        )

    definition = registry.resolve(exercise_id=exercise_id, exercise_key=exercise_key)
    if definition is None:
        return RecognitionOutcome(
            exercise=None,
            recognized=False,
            exercise_id=exercise_id,
            exercise_key=exercise_key,
            reason="identifier_not_in_catalog",
        )
    if not definition.enabled:
        return RecognitionOutcome(
            exercise=None,
            recognized=False,
            exercise_id=exercise_id,
            exercise_key=definition.key,
            reason="exercise_disabled",
        )
    return RecognitionOutcome(
        exercise=definition,
        recognized=True,
        exercise_id=exercise_id,
        exercise_key=definition.key,
        reason="resolved",
    )


@dataclass
class PhaseObservation:
    """Which declared phase (if any) the current measurement falls into."""

    phase: Optional[str]
    status: PostureStatus
    value: Optional[float]
    confidence: Optional[float]
    reason: str
    description: Optional[str] = None

    @property
    def known(self) -> bool:
        return self.phase is not None


def detect_phase(exercise: ExerciseDefinition, features: FrameFeatures) -> PhaseObservation:
    """Classify the phase-signal angle against the declared phase bands.

    Bands are checked in declaration order so a config author controls which
    phase wins if bands ever touch. Falling in no band at all is a transition —
    reported as UNCERTAIN rather than forced into a phase.
    """
    signal_key = exercise.phase_signal_angle
    value = features.angle(signal_key)
    confidence = features.confidence(signal_key)

    if value is None:
        return PhaseObservation(
            phase=None,
            status=PostureStatus.UNCERTAIN,
            value=None,
            confidence=confidence,
            reason="phase_signal_unavailable",
        )

    for phase in exercise.phases:
        if phase.contains(value):
            return PhaseObservation(
                phase=phase.key,
                status=PostureStatus.CORRECT,
                value=value,
                confidence=confidence,
                reason="inside_phase_band",
                description=phase.description,
            )

    return PhaseObservation(
        phase=None,
        status=PostureStatus.UNCERTAIN,
        value=value,
        confidence=confidence,
        reason="between_phase_bands",
    )
