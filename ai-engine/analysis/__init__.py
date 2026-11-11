"""Analysis layer — verdicts, phases and repetition counting.

Pipeline for one frame:

    PoseFrame -> FeatureExtractor -> FrameFeatures
              -> detect_phase()                (where in the exercise?)
              -> evaluate_rules()              (is the posture in range?)
              -> aggregate_status()            (CORRECT | INCORRECT | UNCERTAIN)
              -> update_repetition()           (how many reps so far?)

The modules are deliberately pure: no I/O, no global state, no randomness —
so every verdict can be reproduced from the same inputs in a unit test.
"""

from analysis.posture import (
    RuleOutcome,
    aggregate_status,
    build_feedback,
    evaluate_rules,
    overall_accuracy,
    to_deviation,
)
from analysis.recognition import PhaseObservation, RecognitionOutcome, detect_phase, recognize
from analysis.repetition import RepetitionState, update_repetition

__all__ = [
    "RuleOutcome",
    "aggregate_status",
    "build_feedback",
    "evaluate_rules",
    "overall_accuracy",
    "to_deviation",
    "PhaseObservation",
    "RecognitionOutcome",
    "detect_phase",
    "recognize",
    "RepetitionState",
    "update_repetition",
]
