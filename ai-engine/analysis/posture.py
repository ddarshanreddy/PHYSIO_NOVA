"""Module C — posture analysis.

Turns one frame's numeric features into a three-valued verdict by evaluating
the exercise's declarative rules.

The whole point of this module is the third state. `INCORRECT` means *we
measured something and it is out of range*. `UNCERTAIN` means *we did not get a
trustworthy measurement* — missing landmark, occluded joint, below the
confidence floor, or a criterion the camera cannot see at all. The two must
never collapse into each other, because telling a patient their posture is
wrong when the camera simply could not see their hip is worse than saying
nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from exercises.schema import ExerciseDefinition, PostureRule
from features.angles import FrameFeatures, is_within
from schemas.landmarks import PoseFrame
from schemas.responses import DetectedDeviation, PostureStatus, Severity

__all__ = [
    "RuleOutcome",
    "evaluate_rules",
    "aggregate_status",
    "overall_accuracy",
    "build_feedback",
    "to_deviation",
]

_SEVERITY_ORDER = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2}


@dataclass
class RuleOutcome:
    """Result of evaluating one rule against one frame."""

    rule_id: str
    description: str
    joint: str
    status: PostureStatus
    severity: Severity
    deviation_message: str
    correction_message: str
    phase: str = "any"
    measured: Optional[float] = None
    threshold_low: Optional[float] = None
    threshold_high: Optional[float] = None
    reason: Optional[str] = None

    @property
    def failed(self) -> bool:
        return self.status != PostureStatus.CORRECT


def _required_visibility(frame: PoseFrame, exercise: ExerciseDefinition) -> Optional[float]:
    """Worst visibility across the exercise's *required* landmarks.

    The minimum, not the mean: the rule asks "can the camera see all of it?",
    and a single occluded joint is enough to say no. Averaging would let a
    well-lit torso mask a hip that is entirely out of shot. Returns None as
    soon as one required landmark is absent outright.
    """
    worst: Optional[float] = None
    for name in exercise.required_landmarks:
        point = frame.get(name)
        if point is None:
            return None
        value = point.visibility if point.visibility is not None else 1.0
        worst = value if worst is None else min(worst, value)
    return worst


def evaluate_rules(
    exercise: ExerciseDefinition,
    phase: Optional[str],
    frame: PoseFrame,
    features: FrameFeatures,
) -> List[RuleOutcome]:
    """Evaluate every applicable rule for one frame.

    A rule whose ``phase`` does not match the observed phase is **not
    applicable** and is omitted entirely — failing it would report a fault that
    the movement simply has not reached yet.
    """
    outcomes: List[RuleOutcome] = []
    min_vis = exercise.confidence.min_landmark_visibility

    for rule in exercise.rules:
        if not rule.enabled:
            continue
        if rule.phase not in ("any", None, phase):
            continue
        outcomes.append(_evaluate_one(rule, exercise, frame, features, min_vis))
    return outcomes


def _evaluate_one(
    rule: PostureRule,
    exercise: ExerciseDefinition,
    frame: PoseFrame,
    features: FrameFeatures,
    min_visibility: float,
) -> RuleOutcome:
    base = dict(
        rule_id=rule.rule_id,
        description=rule.description,
        joint=rule.joint,
        severity=rule.severity,
        deviation_message=rule.deviation_message,
        correction_message=rule.correction_message,
        phase=rule.phase,
        threshold_low=rule.min,
        threshold_high=rule.max,
    )

    # Declared-unobservable criterion: an honest "we cannot see this", always.
    if rule.kind == "unobservable":
        return RuleOutcome(
            status=PostureStatus.UNCERTAIN,
            reason="criterion_not_observable_by_pose_estimation",
            **base,
        )

    if rule.kind == "visibility":
        observed = _required_visibility(frame, exercise)
        if observed is None:
            return RuleOutcome(
                status=PostureStatus.UNCERTAIN,
                reason="required_landmarks_missing",
                **base,
            )
        status = PostureStatus.CORRECT if observed >= (rule.min or 0.0) else PostureStatus.INCORRECT
        return RuleOutcome(
            status=status, measured=observed, reason=None if status == PostureStatus.CORRECT else "below_visibility_floor", **base
        )

    if rule.kind == "angle_range":
        key = rule.angle_key or ""
        observed = features.angle(key)
        confidence = features.confidence(key)
        if observed is None:
            return RuleOutcome(
                status=PostureStatus.UNCERTAIN,
                reason="angle_unavailable",
                **base,
            )
        if confidence is not None and confidence < min_visibility:
            return RuleOutcome(
                status=PostureStatus.UNCERTAIN,
                reason="angle_below_confidence_floor",
                measured=observed,
                **base,
            )
        ok = _band_ok(observed, rule.min, rule.max)
        return RuleOutcome(
            status=PostureStatus.CORRECT if ok else PostureStatus.INCORRECT,
            measured=observed,
            reason=None if ok else "out_of_range",
            **base,
        )

    if rule.kind == "distance_range":
        key = rule.distance_key or ""
        observed = features.distances.get(key)
        if observed is None:
            return RuleOutcome(
                status=PostureStatus.UNCERTAIN,
                reason="distance_unavailable",
                **base,
            )
        ok = _band_ok(observed, rule.min, rule.max)
        return RuleOutcome(
            status=PostureStatus.CORRECT if ok else PostureStatus.INCORRECT,
            measured=observed,
            reason=None if ok else "out_of_range",
            **base,
        )

    # Unreachable while the schema validates, but never silently succeed.
    return RuleOutcome(
        status=PostureStatus.UNCERTAIN,
        reason=f"unsupported_rule_kind:{rule.kind}",
        **base,
    )


def _band_ok(value: float, low: Optional[float], high: Optional[float]) -> bool:
    if low is None and high is None:
        return True
    if low is None:
        return value <= float(high)  # type: ignore[arg-type]
    if high is None:
        return value >= float(low)
    return is_within(value, float(low), float(high))


def aggregate_status(outcomes: Sequence[RuleOutcome]) -> PostureStatus:
    """Any definite INCORRECT wins; otherwise any UNCERTAIN wins; else CORRECT."""
    applicable = list(outcomes)
    if not applicable:
        return PostureStatus.UNCERTAIN
    if any(o.status == PostureStatus.INCORRECT for o in applicable):
        return PostureStatus.INCORRECT
    if any(o.status == PostureStatus.UNCERTAIN for o in applicable):
        return PostureStatus.UNCERTAIN
    return PostureStatus.CORRECT


def overall_accuracy(outcomes: Sequence[RuleOutcome]) -> Optional[float]:
    """Share of *decidable* rules that passed, in percent.

    UNCERTAIN outcomes are excluded rather than counted as failures: a rule the
    camera could not evaluate says nothing about performance, and scoring it as
    0 % would read as a confident claim of bad posture. When nothing was
    decidable the result is ``None`` — "no measurement", not "0 %".
    """
    decidable = [o for o in outcomes if o.status != PostureStatus.UNCERTAIN]
    if not decidable:
        return None
    passed = sum(1 for o in decidable if o.status == PostureStatus.CORRECT)
    return round(100.0 * passed / len(decidable), 1)


def to_deviation(outcome: RuleOutcome) -> DetectedDeviation:
    """Shape a failure for the wire.

    ``message`` carries the *actionable* correction (matching its contract
    description); the raw observation travels in the result's ``feedback`` list.
    """
    return DetectedDeviation(
        ruleId=outcome.rule_id,
        joint=outcome.joint,
        status=outcome.status,
        severity=outcome.severity,
        message=outcome.correction_message,
        measured=outcome.measured,
        threshold=None,
        thresholdLow=outcome.threshold_low,
        thresholdHigh=outcome.threshold_high,
        phase=outcome.phase,
    )


def build_feedback(
    exercise: ExerciseDefinition,
    status: PostureStatus,
    outcomes: Sequence[RuleOutcome],
) -> List[str]:
    """Patient-facing messages for this frame.

    Failures read as "observation + correction" so the patient knows both what
    the camera saw and what to do about it.
    """
    failed = sorted(
        (o for o in outcomes if o.status == PostureStatus.INCORRECT),
        key=lambda o: _SEVERITY_ORDER.get(o.severity, 9),
    )
    if failed:
        return [f"{o.deviation_message} {o.correction_message}" for o in failed]

    if status == PostureStatus.UNCERTAIN:
        return [exercise.feedback.uncertain]

    if exercise.feedback.correct:
        # Deterministic pick — a rotating message would need RNG, and a fake
        # sense of variety is not worth the nondeterminism in tests.
        return [exercise.feedback.correct[0]]
    return []
