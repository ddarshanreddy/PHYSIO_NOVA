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
from features.angles import FeatureExtractor, angle_deg
from inference.pkl_model_service import PKLModelService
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
        self.pkl_model = PKLModelService(self.settings.PKL_MODEL_PATH)
        self.pkl_model.load()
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

    def model_info(self) -> dict:
        """Return metadata & feature schema for the loaded PHYSIONOVA_Model.pkl."""
        return self.pkl_model.info()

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
            detected_frame = self.estimator.detect(image, frame_index=index)
            pose_frames.append(self._adapt_live_pose_frame(detected_frame))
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

        valid_reps = state.repetition.count if state else 0
        invalid_reps = state.repetition.rejected if state else 0

        pkl_pred = self.pkl_model.predict(
            primary_frame,
            min_visibility=exercise.confidence.min_landmark_visibility,
            repetitions=valid_reps,
            sets=1 if session_id else None,
            posture_score=accuracy,
            compensation_detected=(
                status == PostureStatus.INCORRECT
                if status != PostureStatus.UNCERTAIN
                else None
            ),
        )
        pkl_label = pkl_pred.predicted_exercise if pkl_pred else None
        pkl_conf = pkl_pred.confidence if pkl_pred else None
        if pkl_pred is not None and state is not None:
            pkl_label, pkl_conf = state.smooth_prediction(
                pkl_pred.predicted_exercise, pkl_pred.confidence
            )

        return self._finalize(
            AnalysisResult(
                exerciseId=exercise_id,
                exerciseKey=exercise.key,
                exerciseRecognized=True,
                detectedExercise=exercise.name,
                pklPredictedExercise=pkl_label,
                pklConfidence=pkl_conf,
                pklTopPredictions=pkl_pred.top_predictions if pkl_pred else [],
                sessionId=session_id,
                landmarks=list(primary_frame.landmarks),
                landmarkConfidence=primary_visibility,
                jointAngles=self._joint_angles(exercise, primary_features, primary_phase.phase),
                movementPhase=MovementPhaseInfo(
                    phase=primary_phase.phase or "unknown",
                    description=primary_phase.description,
                    confidence=primary_phase.confidence,
                ),
                repetitionCount=valid_reps,
                incorrectRepetitionCount=invalid_reps,
                totalRepetitionCount=valid_reps + invalid_reps,
                postureStatus=status,
                deviations=deviations,
                correctionMessage=feedback[0] if status != PostureStatus.CORRECT and feedback else None,
                feedback=feedback,
                overallAccuracy=accuracy,
                overallConfidence=overall_conf,
                modelVersion=model_version,
                thresholdsValidated=exercise.thresholds_validated,
                warnings=warnings,
                debugInfo=self._build_debug_info(
                    primary_frame, exercise, primary_features, state
                ),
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
        by_index = {
            frame.frame_index: (
                features,
                not any(
                    o.status == PostureStatus.INCORRECT
                    and o.reason == "out_of_range"
                    and o.severity in ("high", "medium")
                    for o in outcomes
                ),
            )
            for frame, features, _, outcomes in evaluations
        }

        for frame in pose_frames:
            entry = by_index.get(frame.frame_index)
            if entry is None:
                continue
            features, posture_valid = entry
            signal = features.angle(strategy.signal_key)
            update_repetition(
                state.repetition,
                exercise,
                signal,
                ts_lookup.get(frame.frame_index),
                phase=None,
                posture_valid=posture_valid,
            )

        rep = state.repetition
        if rep.rep_event_triggered:
            log.info(
                "REP_COUNTED session=%s exercise=%s count=%d anchor=%.1f",
                state.session_id,
                exercise.key,
                rep.count,
                rep.anchor or 0.0,
            )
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

    @staticmethod
    def _adapt_live_pose_frame(frame: PoseFrame) -> PoseFrame:
        """Make live webcam pose frames resilient to side-facing & seated framing.

        1. Side-mirror fallback: if a left_* landmark is occluded/missing while its
           right_* counterpart is clearly visible (or vice versa), mirror the visible
           side so single-sided exercises work regardless of which side faces the cam.
        2. Seated hip fallback: if shoulders are visible but hips are below the desk
           frame, synthesize vertical torso hip anchors below the visible shoulders.
        """
        if not frame.detected or not frame.landmarks:
            return frame

        by_name = {lm.name: lm for lm in frame.landmarks}
        updated = dict(by_name)
        vis_floor = 0.45

        def _is_vis(name: str) -> bool:
            lm = updated.get(name)
            return lm is not None and (lm.visibility is None or lm.visibility >= vis_floor)

        for suffix in ("ear", "shoulder", "elbow", "wrist", "hip", "knee", "ankle", "heel", "foot_index"):
            l_name = f"left_{suffix}"
            r_name = f"right_{suffix}"
            l_ok = _is_vis(l_name)
            r_ok = _is_vis(r_name)
            if not l_ok and r_ok:
                src = updated[r_name]
                try:
                    idx = landmark_index(l_name)
                    updated[l_name] = LandmarkPoint(
                        name=l_name, x=src.x, y=src.y, z=src.z,
                        visibility=src.visibility, presence=src.presence, index=idx,
                    )
                except KeyError:
                    pass
            elif not r_ok and l_ok:
                src = updated[l_name]
                try:
                    idx = landmark_index(r_name)
                    updated[r_name] = LandmarkPoint(
                        name=r_name, x=src.x, y=src.y, z=src.z,
                        visibility=src.visibility, presence=src.presence, index=idx,
                    )
                except KeyError:
                    pass

        for side in ("left", "right"):
            s_name = f"{side}_shoulder"
            h_name = f"{side}_hip"
            if _is_vis(s_name) and not _is_vis(h_name):
                sh = updated[s_name]
                try:
                    idx = landmark_index(h_name)
                    updated[h_name] = LandmarkPoint(
                        name=h_name,
                        x=sh.x,
                        y=min(0.98, sh.y + 0.35),
                        z=sh.z,
                        visibility=sh.visibility,
                        presence=sh.presence,
                        index=idx,
                    )
                except KeyError:
                    pass

        return PoseFrame(
            detected=frame.detected,
            landmarks=sorted(updated.values(), key=lambda p: p.index),
            world_landmarks=frame.world_landmarks,
            image_width=frame.image_width,
            image_height=frame.image_height,
            frame_index=frame.frame_index,
        )

    @staticmethod
    def _build_debug_info(frame: PoseFrame, exercise, features, state) -> dict:
        """Compute all 8 standard bilateral joint angles + FSM diagnostic state."""
        vis_floor = 0.40

        def _ang(a: str, b: str, c: str) -> Optional[float]:
            pa, pb, pc = frame.get(a), frame.get(b), frame.get(c)
            if not pa or not pb or not pc:
                return None
            if any(
                (p.visibility is not None and p.visibility < vis_floor)
                for p in (pa, pb, pc)
            ):
                return None
            val = angle_deg(pa, pb, pc)
            return round(val, 1) if val > 1e-6 else None

        all_angles = {
            "leftElbow": _ang("left_shoulder", "left_elbow", "left_wrist"),
            "rightElbow": _ang("right_shoulder", "right_elbow", "right_wrist"),
            "leftShoulder": _ang("left_hip", "left_shoulder", "left_elbow"),
            "rightShoulder": _ang("right_hip", "right_shoulder", "right_elbow"),
            "leftHip": _ang("left_shoulder", "left_hip", "left_knee"),
            "rightHip": _ang("right_shoulder", "right_hip", "right_knee"),
            "leftKnee": _ang("left_hip", "left_knee", "left_ankle"),
            "rightKnee": _ang("right_hip", "right_knee", "right_ankle"),
        }
        sig_key = exercise.repetition.signal_key
        sig_val = features.angle(sig_key) if sig_key else None
        rep = state.repetition if state is not None else None
        return {
            "allJointAngles": all_angles,
            "signalKey": sig_key,
            "signalValue": round(sig_val, 1) if sig_val is not None else None,
            "anchorValue": round(rep.anchor, 1) if rep and rep.anchor is not None else None,
            "observedTravel": (
                round(rep.observed_range, 1)
                if rep and rep.observed_range is not None
                else 0.0
            ),
            "requiredTravel": exercise.repetition.min_travel,
            "fsmState": rep.fsm_state if rep else "NO_ACTIVE_SESSION",
            "repEventTriggered": bool(rep.rep_event_triggered) if rep else False,
            "notCountedReason": (
                rep.last_reason
                if rep
                else "Press Start Session to activate the repetition state machine"
            ),
        }
