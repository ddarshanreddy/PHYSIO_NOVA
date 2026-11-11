"""Exercise configuration system — declarative catalog of supported exercises."""

from exercises.registry import CatalogError, ExerciseRegistry, load_registry
from exercises.schema import (
    PLACEHOLDER_NOTE,
    AngleSpec,
    AngleTarget,
    CameraRequirement,
    ConfidenceRequirement,
    DistanceSpec,
    ExerciseDefinition,
    FeedbackMessages,
    PhaseDefinition,
    PostureRule,
    RepetitionStrategy,
    SafetyConsiderations,
    ThresholdValidation,
)

__all__ = [
    "PLACEHOLDER_NOTE",
    "AngleSpec",
    "AngleTarget",
    "CameraRequirement",
    "CatalogError",
    "ConfidenceRequirement",
    "DistanceSpec",
    "ExerciseDefinition",
    "ExerciseRegistry",
    "FeedbackMessages",
    "PhaseDefinition",
    "PostureRule",
    "RepetitionStrategy",
    "SafetyConsiderations",
    "ThresholdValidation",
    "load_registry",
]
