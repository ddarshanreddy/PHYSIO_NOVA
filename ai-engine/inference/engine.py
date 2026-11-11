"""Inference orchestration — the engine's single entry point.

    frames / landmarks
        -> pose estimation          (pose.PoseEstimator)
        -> feature extraction       (features.FeatureExtractor)
        -> phase detection          (analysis.recognition.detect_phase)
        -> rule evaluation          (analysis.posture.evaluate_rules)
        -> repetition counting      (analysis.repetition.update_repetition)
        -> AnalysisResult

Everything that can be decided from configuration alone happens here, once, so
the HTTP layer stays a thin adapter and the same pipeline serves the multipart
``/analyze`` route, the JSON frame route and the landmark-only WebSocket relay.
"""

from __future__ import annotations

import time
from typing import List, Optional, Sequence

from analysis import (
    RepetitionState,
    aggregate_status,
    build_feedback,
    detect_phase,
    evaluate_rules,
    overall_accuracy,
    recognize,
    to_deviation,
    update_repetition,
)
from analysis.posture import RuleOutcome
from core.config import Settings, get_settings
from core.logging import get_logger
from exercises.registry import CatalogError, ExerciseRegistry
from exercises.schema import FeedbackMessages
from features.angles import FeatureExtractor
from inference.state import SessionStore
from pose.landmarker import PoseEstimator, decode_frame
from schemas.landmarks import LandmarkPoint, PoseFrame, landmark_index
from schemas.responses import (
    AnalysisResult,
    ExerciseListResponse,
    ExerciseSummary,
    HealthResponse,
    JointAngle,
    LandmarkInput,
    MovementPhaseInfo,
    PostureStatus,
)

log = get_logger("inference")

__all__ = ["AnalysisEngine", "EngineError"]

THRESHOLDS_WARNING = (
    "Configured thresholds are placeholders and require clinical validation "
    "(thresholdsValidated=false)."
)
NO_POSE_WARNING = "No person detected in {detected} of {total} frame(s)."
LOW_CONFIDENCE_WARNING = (
    "Landmark confidence {value:.2f} is below the configured floor "
    "{floor:.2f}; verdict downgraded to UNCERTAIN."
)
REPETITION_RANGE_WARNING = (
    "Repetition signal travelled {travel:.1f} of the {required:.1f} required "
    "units, so no repetition could be counted."
)


class EngineError(RuntimeError):
    """Raised for conditions the HTTP layer must translate into a status code."""


class AnalysisEngine:
    """Stateful service object: catalog + pose backend + session store."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        registry: Optional[ExerciseRegistry] = None,
        estimator: Optional[PoseEstimator] = None,
        sessions: Optional[SessionStore] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._registry_error: Optional[str] = None
        self._started_at = time.monotonic()

        if registry is not None:
            self.registry = registry
        else:
            self.registry = ExerciseRegistry(self.settings)

        # An injected registry is loaded too unless it already is, so tests can
        # supply a stub without re-implementing the failure handling.
        if not self.registry.is_loaded:
            try:
                self.registry.load()
            except CatalogError as exc:
                # A broken catalog degrades the service; it does not stop it.
                # Every analysis then reports exercise_unresolved instead of
                # silently running against a stale or partial catalog.
                self._registry_error = str(exc)
                log.error("Exercise catalog failed to load: %s", exc)

        self.estimator = estimator or PoseEstimator(self.settings)
        self.sessions = sessions or SessionStore(
            ttl_seconds=self.settings.SESSION_STATE_TTL_SECONDS,
            max_sessions=self.settings.SESSION_STATE_MAX_ENTRIES,
        )

    # -- health ---------------------------------------------------------------

    @property
    def registry_error(self) -> Optional[str]:
        return self._registry_error

    def health(self) -> HealthResponse:
        if self._registry_error:
            status = "degraded"
        elif self.estimator.load_error:
            status = "degraded"
        else:
            status = "ready"
        return HealthResponse(
            status=status,
            modelVersion=self.settings.MODEL_VERSION,
            engineVersion=self.settings.VERSION,
            poseModelLoaded=self.estimator.is_loaded,
            poseModelPath=str(self.settings.resolved_pose_model_path),
            poseModelVariant=self.settings.POSE_MODEL_VARIANT,
            exerciseCount=len(self.registry),
            uptimeSeconds=round(time.monotonic() - self._started_at, 3),
            device=self.settings.INFERENCE_DEVICE,
            detail=self._registry_error or self.estimator.load_error,
        )

    def exercise_list(self) -> ExerciseListResponse:
        summaries = [
            ExerciseSummary(
                key=e.key,
                name=e.name,
                condition=e.condition,
                bodyRegion=e.body_region,
                backendConditionName=e.backend_condition_name,
                backendExerciseTitle=e.backend_exercise_title,
                phases=e.phase_keys,
                requiredLandmarks=list(e.required_landmarks),
                camera=e.camera.model_dump(),
                ruleCount=len(e.rules),
                enabled=e.enabled,
                thresholdsValidated=e.thresholds_validated,
            )
            for e in self.registry.all()
        ]
        return ExerciseListResponse(exercises=summaries, total=len(summaries))

    def close(self) -> None:
        self.estimator.close()

    # -- entry points ---------------------------------------------------------

    def analyze_encoded(
        self,
        frames: Sequence[bytes],
        *,
        exercise_id: Optional[str] = None,
        exercise_key: Optional[str] = None,
        session_id: Optional[str] = None,
        timestamps_ms: Optional[Sequence[Optional[int]]] = None,
    ) -> AnalysisResult:
        """Decode and analyse encoded image frames.

        Raises ``ValueError`` when a frame is not a decodable image — the API
        maps that to HTTP 422 rather than reporting a posture verdict for bytes
        it could not read.
        """
        if not frames:
            raise EngineError("At least one frame is required")
        if len(frames) > self.settings.MAX_FRAMES_PER_REQUEST:
            raise EngineError(
                f"At most {self.settings.MAX_FRAMES_PER_REQUEST} frames per request"
            )

        pose_frames: List[PoseFrame] = []
        for index, data in enumerate(frames):
            image = decode_frame(data)  # ValueError -> caller maps to 422
            pose_frames.append(self.estimator.detect(image, frame_index=index))
        return self.analyze_pose_frames(
            pose_frames,
            exercise_id=exercise_id,
            exercise_key=exercise_key,
            session_id=session_id,
            timestamps_ms=timestamps_ms,
        )

    def analyze_landmarks(
        self,
        landmarks: Sequence[LandmarkInput],
        *,
        exercise_id: Optional[str] = None,
        exercise_key: Optional[str] = None,
        session_id: Optional[str] = None,
        timestamp_ms: Optional[int] = None,
        frame_index: int = 0,
        maintain_state: bool = True,
    ) -> AnalysisResult:
        """Analyse landmarks supplied by a trusted upstream caller.

        Used by the WebSocket relay, which already runs pose estimation in the
        browser. Skipping re-estimation here halves latency on the live path.
        """
        frame = self._frame_from_landmarks(landmarks, frame_index=frame_index)
        return self._run(
            [frame],
            exercise_id=exercise_id,
            exercise_key=exercise_key,
            session_id=session_id if maintain_state else None,
            timestamps_ms=[timestamp_ms],
        )

    def analyze_pose_frames(
        self,
        pose_frames: Sequence[PoseFrame],
        *,
        exercise_id: Optional[str] = None,
        exercise_key: Optional[str] = None,
        session_id: Optional[str] = None,
        timestamps_ms: Optional[Sequence[Optional[int]]] = None,
    ) -> AnalysisResult:
        if not pose_frames:
            raise EngineError("At least one frame is required")
        return self._run(
            list(pose_frames),
            exercise_id=exercise_id,
            exercise_key=exercise_key,
            session_id=session_id,
            timestamps_ms=timestamps_ms,
        )

    # -- pipeline -------------------------------------------------------------

    def _run(
        self,
        pose_frames: List[PoseFrame],
        *,
        exercise_id: Optional[str],
        exercise_key: Optional[str],
        session_id: Optional[str],
        timestamps_ms: Optional[Sequence[Optional[int]]],
    ) -> AnalysisResult:
        started = time.perf_counter()
        model_version = self.settings.MODEL_VERSION
        warnings: List[str] = []

        recognition = recognize(self.registry, exercise_id=exercise_id, exercise_key=exercise_key)
        exercise = recognition.exercise

        # Unresolved exercise: a well-formed, honest, UNCERTAIN result. The
        # backend needs HTTP 200 to persist the attempt, so this is not an error.
        if exercise is None:
            reason = recognition.reason
            if self._registry_error:
                reason = "catalog_unavailable"
            return self._finalize(
                AnalysisResult(
                    exerciseId=exercise_id,
                    exerciseKey=exercise_key,
                    exerciseRecognized=False,
                    detectedExercise=None,
                    sessionId=session_id,
                    postureStatus=PostureStatus.UNCERTAIN,
                    feedback=[self._unsupported_message()],
                    warnings=[
                        f"exercise_unresolved: {reason}",
                        "No posture verdict was produced for an exercise the engine cannot identify.",
                    ],
                    modelVersion=model_version,
                ),
                started,
            )

        if not exercise.thresholds_validated:
            warnings.append(THRESHOLDS_WARNING)
        warnings.append(
            "recognition is identity-based (declared exerciseId/exerciseKey); "
            "no motion-classification model is in use."
        )

        state = None
        if session_id:
            state = self.sessions.get_or_create(session_id, exercise.key)

        detected = [f for f in pose_frames if f.detected]
        if not detected:
            feedback = [exercise.feedback.no_pose]
            return self._finalize(
                AnalysisResult(
                    exerciseId=exercise_id,
                    exerciseKey=exercise.key,
                    exerciseRecognized=True,
                    detectedExercise=exercise.name,
                    sessionId=session_id,
                    postureStatus=PostureStatus.UNCERTAIN,
                    feedback=feedback,
                    repetitionCount=state.repetition.count if state else 0,
                    thresholdsValidated=exercise.thresholds_validated,
                    warnings=warnings + [NO_POSE_WARNING.format(detected=0, total=len(pose_frames))],
                    modelVersion=model_version,
                ),
                started,
            )

        if len(detected) != len(pose_frames):
            warnings.append(
                NO_POSE_WARNING.format(detected=len(detected), total=len(pose_frames))
            )

        extractor = FeatureExtractor(
            min_visibility=exercise.confidence.min_landmark_visibility
        )

        evaluations = []  # (frame, features, phase_observation, outcomes)
        for frame in detected:
            features = extractor.extract(
                frame, exercise.angles, exercise.distances, frame_index=frame.frame_index
            )
            if state is not None:
                self._smooth_signal(state, exercise, features)
            observation = detect_phase(exercise, features)
            outcomes = evaluate_rules(exercise, observation.phase, frame, features)
            evaluations.append((frame, features, observation, outcomes))

        self._count_repetitions(
            exercise,
            state,
            evaluations,
            pose_frames,
            timestamps_ms,
            warnings,
        )

        # Primary observation = the most recent frame in which a pose existed:
        # the verdict describes the subject's *current* posture.
        primary_frame, primary_features, primary_phase, primary_outcomes = evaluations[-1]

        status = aggregate_status(primary_outcomes)
        primary_visibility = primary_frame.mean_visibility
        if primary_visibility is not None and primary_visibility < self.settings.MIN_OVERALL_CONFIDENCE:
            # Low-confidence landmarks must never produce a confident INCORRECT.
            if status == PostureStatus.INCORRECT:
                status = PostureStatus.UNCERTAIN
                warnings.append(
                    LOW_CONFIDENCE_WARNING.format(
                        value=primary_visibility,
                        floor=self.settings.MIN_OVERALL_CONFIDENCE,
                    )
                )

        pooled: List[RuleOutcome] = [o for _, _, _, outs in evaluations for o in outs]
        accuracy = overall_accuracy(pooled)
        confidences = [f.mean_visibility for f in detected if f.mean_visibility is not None]
        overall_conf = float(sum(confidences) / len(confidences)) if confidences else None

        feedback = build_feedback(exercise, status, primary_outcomes)
        deviations = [to_deviation(o) for o in primary_outcomes if o.failed]

        return self._finalize(
            AnalysisResult(
                exerciseId=exercise_id,
                exerciseKey=exercise.key,
                exerciseRecognized=True,
                detectedExercise=exercise.name,
                sessionId=session_id,
                landmarks=list(primary_frame.landmarks),
                landmarkConfidence=primary_visibility,
                jointAngles=self._joint_angles(exercise, primary_features, primary_phase.phase),
                movementPhase=MovementPhaseInfo(
                    phase=primary_phase.phase or "unknown",
                    description=primary_phase.description,
                    confidence=primary_phase.confidence,
                ),
                repetitionCount=state.repetition.count if state else 0,
                postureStatus=status,
                deviations=deviations,
                correctionMessage=feedback[0] if status != PostureStatus.CORRECT and feedback else None,
                feedback=feedback,
                overallAccuracy=accuracy,
                overallConfidence=overall_conf,
                modelVersion=model_version,
                thresholdsValidated=exercise.thresholds_validated,
                warnings=warnings,
            ),
            started,
        )

    # -- helpers --------------------------------------------------------------

    @staticmethod
    def _unsupported_message() -> str:
        return FeedbackMessages().unsupported

    def _finalize(self, result: AnalysisResult, started: float) -> AnalysisResult:
        result.processingLatencyMs = round((time.perf_counter() - started) * 1000.0, 2)
        return result

    def _smooth_signal(self, state, exercise, features) -> None:
        """EMA-smooth the phase signal so landmark jitter cannot flip a band."""
        key = exercise.phase_signal_angle
        raw = features.angle(key)
        if raw is None:
            return
        features.angles[key] = state.smooth(key, raw, self.settings.SMOOTHING_ALPHA)

    @staticmethod
    def _joint_angles(exercise, features, phase: Optional[str]) -> List[JointAngle]:
        out: List[JointAngle] = []
        for spec in exercise.angles:
            value = features.angle(spec.key)
            if value is None:
                continue
            target = spec.target_for(phase) if phase else None
            if target is None:
                target = spec.target_for("any")
            optimal: Optional[bool] = None
            if target is not None:
                optimal = target.min <= value <= target.max
            out.append(
                JointAngle(
                    joint=spec.joint,
                    currentAngle=round(value, 2),
                    targetAngleMin=target.min if target else None,
                    targetAngleMax=target.max if target else None,
                    isOptimal=optimal,
                    confidence=features.confidence(spec.key),
                    angleKey=spec.key,
                )
            )
        return out

    def _count_repetitions(
        self,
        exercise,
        state,
        evaluations,
        pose_frames,
        timestamps_ms,
        warnings: List[str],
    ) -> None:
        if state is None:
            return
        strategy = exercise.repetition
        if not strategy.counts_repetitions:
            return

        ts_lookup = self._timestamp_lookup(pose_frames, timestamps_ms)
        by_index = {frame.frame_index: features for frame, features, _, _ in evaluations}

        for frame in pose_frames:
            features = by_index.get(frame.frame_index)
            if features is None:
                continue
            signal = features.angle(strategy.signal_key)
            update_repetition(
                state.repetition,
                exercise,
                signal,
                ts_lookup.get(frame.frame_index),
                phase=None,
            )

        rep = state.repetition
        if rep.count == 0 and rep.rejected == 0 and rep.observed_range is not None:
            if rep.observed_range < strategy.min_travel:
                warnings.append(
                    REPETITION_RANGE_WARNING.format(
                        travel=rep.observed_range, required=strategy.min_travel
                    )
                )

    def _timestamp_lookup(
        self,
        pose_frames: Sequence[PoseFrame],
        timestamps_ms: Optional[Sequence[Optional[int]]],
    ) -> dict:
        """Frame index -> timestamp in ms.

        Explicit timestamps win. Otherwise a single frame uses the wall clock
        (so a streaming session sees monotonic time across requests) and a batch
        is assumed to be 30 fps, which is the capture rate the frontend uses.
        """
        if timestamps_ms is not None and len(timestamps_ms) == len(pose_frames):
            resolved = []
            fallback = 0
            for given in timestamps_ms:
                if given is None:
                    fallback += 33
                    resolved.append(fallback)
                else:
                    fallback = int(given)
                    resolved.append(fallback)
            return {f.frame_index: ts for f, ts in zip(pose_frames, resolved)}

        if len(pose_frames) == 1:
            return {pose_frames[0].frame_index: int(time.time() * 1000)}
        return {
            frame.frame_index: index * 33 for index, frame in enumerate(pose_frames)
        }

    @staticmethod
    def _frame_from_landmarks(
        landmarks: Sequence[LandmarkInput], frame_index: int = 0
    ) -> PoseFrame:
        """Build a PoseFrame from schema-validated landmarks.

        Names are re-resolved through the topology so a caller cannot inject a
        fake index; unknown names are dropped instead of shifting every
        subsequent point onto the wrong joint.
        """
        points: List[LandmarkPoint] = []
        for item in landmarks:
            try:
                index = landmark_index(item.name)
            except KeyError:
                continue
            points.append(
                LandmarkPoint(
                    name=item.name,
                    x=float(item.x),
                    y=float(item.y),
                    z=float(item.z or 0.0),
                    visibility=item.visibility,
                    index=index,
                )
            )
        return PoseFrame(
            detected=bool(points),
            landmarks=points,
            frame_index=frame_index,
        )
