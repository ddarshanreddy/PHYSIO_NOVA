"""MediaPipe PoseLandmarker wrapper — the engine's only pose backend.

Design notes
------------
* **Lazy + resilient.** The landmarker is created on first use, not at import,
  so the API can boot and serve `/health` with ``poseModelLoaded: false``.
* **Never fabricates.** No pose in the frame returns ``PoseFrame(detected=False)``
  with an empty landmark list — it is not an error.
* **Explicit failure.** A missing/unreadable model bundle raises
  ``PoseEstimatorError`` so callers can distinguish "engine degraded" from
  "engine healthy".
"""

from __future__ import annotations

import os
import tempfile
import time
import urllib.error
import urllib.request
from typing import Optional

import cv2
import numpy as np

from core.config import Settings, get_settings
from core.logging import get_logger
from schemas.landmarks import (
    POSE_LANDMARK_COUNT,
    POSE_LANDMARK_NAMES,
    LandmarkPoint,
    PoseFrame,
)

log = get_logger("pose")

try:  # pragma: no cover - import shape is environment dependent
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python.vision import (
        PoseLandmarker,
        PoseLandmarkerOptions,
        RunningMode,
    )
    _MP_IMPORT_ERROR: Optional[Exception] = None
except Exception as exc:  # pragma: no cover
    mp = None  # type: ignore[assignment]
    PoseLandmarker = None  # type: ignore[assignment]
    _MP_IMPORT_ERROR = exc


class PoseEstimatorError(RuntimeError):
    """Raised when the pose model cannot be loaded or the backend is unusable."""


# --- frame helpers --------------------------------------------------------------


def decode_frame(data: bytes) -> np.ndarray:
    """Decode encoded image bytes to an HxWx3 BGR uint8 array.

    Raises ``ValueError`` on anything that is not a decodable image — the caller
    maps this to HTTP 422.
    """
    if not data:
        raise ValueError("Empty frame payload")
    buffer = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise ValueError("Frame could not be decoded as an image")
    return image


def encode_frame(image: np.ndarray, extension: str = ".png") -> bytes:
    """Encode a BGR image back to bytes (used by tests and diagnostics)."""
    ok, buffer = cv2.imencode(extension, image)
    if not ok:
        raise ValueError(f"Could not encode frame as {extension}")
    return buffer.tobytes()


def to_rgb(image_bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)


class PoseEstimator:
    """Thread-unsafe by design: one instance per worker process/thread."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self._landmarker = None
        self._load_error: Optional[str] = None
        self._loaded_at: Optional[float] = None
        self._model_bytes: int = 0
        self._last_video_ts_ms: int = -1

    # -- lifecycle ----------------------------------------------------------

    @property
    def is_loaded(self) -> bool:
        return self._landmarker is not None

    @property
    def load_error(self) -> Optional[str]:
        return self._load_error

    @property
    def model_path(self) -> str:
        return str(self.settings.resolved_pose_model_path)

    @property
    def model_size_bytes(self) -> int:
        return self._model_bytes

    def ensure_loaded(self) -> None:
        """Create the landmarker, downloading the official bundle if configured.

        Raises ``PoseEstimatorError`` when the model cannot be obtained — the
        API translates that into HTTP 503.
        """
        if self._landmarker is not None:
            return
        if _MP_IMPORT_ERROR is not None:
            self._load_error = f"mediapipe import failed: {_MP_IMPORT_ERROR}"
            raise PoseEstimatorError(self._load_error)

        model_path = self.settings.resolved_pose_model_path
        if not model_path.exists():
            if not self.settings.POSE_AUTO_DOWNLOAD:
                self._load_error = f"Pose model not found at {model_path} and POSE_AUTO_DOWNLOAD is false"
                raise PoseEstimatorError(self._load_error)
            try:
                self._download(model_path)
            except Exception as exc:
                self._load_error = f"Pose model download failed: {exc}"
                raise PoseEstimatorError(self._load_error) from exc

        try:
            options = PoseLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(model_path)),
                running_mode=RunningMode.IMAGE,
                num_poses=1,
                min_pose_detection_confidence=self.settings.POSE_DETECTION_CONFIDENCE,
                min_pose_presence_confidence=self.settings.POSE_PRESENCE_CONFIDENCE,
                min_tracking_confidence=self.settings.POSE_TRACKING_CONFIDENCE,
            )
            self._landmarker = PoseLandmarker.create_from_options(options)
        except Exception as exc:
            self._load_error = f"Pose model failed to initialise: {exc}"
            raise PoseEstimatorError(self._load_error) from exc

        self._model_bytes = model_path.stat().st_size
        self._loaded_at = time.time()
        self._load_error = None
        log.info("PoseLandmarker loaded (variant=%s, %.1f MB)",
                 self.settings.POSE_MODEL_VARIANT, self._model_bytes / 1024 / 1024)

    def close(self) -> None:
        if self._landmarker is not None:
            try:
                self._landmarker.close()
            finally:
                self._landmarker = None
                self._last_video_ts_ms = -1

    def _download(self, target: "os.PathLike[str] | str") -> None:
        url = self.settings.model_asset_url
        target_path = os.fspath(target)
        os.makedirs(os.path.dirname(target_path) or ".", exist_ok=True)
        log.info("Downloading official pose model bundle: %s", url)
        started = time.time()
        # Download to a temp file in the target directory, then rename atomically
        # so a half-written bundle can never be picked up by a later start.
        handle, tmp_path = tempfile.mkstemp(
            dir=os.path.dirname(target_path) or ".", suffix=".task.part"
        )
        os.close(handle)
        try:
            urllib.request.urlretrieve(url, tmp_path)
            os.replace(tmp_path, target_path)
        except (urllib.error.URLError, OSError) as exc:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise PoseEstimatorError(f"Could not download pose model: {exc}") from exc
        log.info("Model downloaded in %.1fs", time.time() - started)

    # -- inference ----------------------------------------------------------

    def detect(self, image_bgr: np.ndarray, frame_index: int = 0) -> PoseFrame:
        """Run single-image pose estimation.

        ``image_bgr`` must be a non-empty HxWx3 uint8 array (BGR, as decoded by
        OpenCV). Returns an undetected frame rather than raising when nobody is
        in view.
        """
        self.ensure_loaded()
        rgb = self._prepare(image_bgr)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect(image)  # type: ignore[union-attr]
        return self._to_frame(result, image_bgr.shape, frame_index)

    def detect_video_frame(
        self, image_bgr: np.ndarray, timestamp_ms: int, frame_index: int = 0
    ) -> PoseFrame:
        """Tracking variant for a live webcam/WebSocket stream.

        MediaPipe requires strictly increasing timestamps; inputs that violate
        that are nudged forward instead of raising.
        """
        self.ensure_loaded()
        if timestamp_ms <= self._last_video_ts_ms:
            timestamp_ms = self._last_video_ts_ms + 1
        self._last_video_ts_ms = timestamp_ms
        rgb = self._prepare(image_bgr)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(  # type: ignore[union-attr]
            image, int(timestamp_ms)
        )
        return self._to_frame(result, image_bgr.shape, frame_index)

    @staticmethod
    def _prepare(image_bgr: np.ndarray) -> np.ndarray:
        if not isinstance(image_bgr, np.ndarray):
            raise ValueError("Frame must be a numpy array")
        if image_bgr.ndim != 3 or image_bgr.shape[2] != 3:
            raise ValueError(f"Expected HxWx3 frame, got shape {image_bgr.shape}")
        if image_bgr.dtype != np.uint8:
            raise ValueError(f"Expected uint8 frame, got {image_bgr.dtype}")
        if image_bgr.size == 0:
            raise ValueError("Empty frame")
        return np.ascontiguousarray(to_rgb(image_bgr))

    def _to_frame(self, result, shape, frame_index: int) -> PoseFrame:
        height, width = shape[0], shape[1]
        sets = getattr(result, "pose_landmarks", None) or []
        world_sets = getattr(result, "pose_world_landmarks", None) or []
        if not sets:
            return PoseFrame(
                detected=False, image_width=width, image_height=height,
                frame_index=frame_index,
            )

        raw = sets[0]
        world = world_sets[0] if world_sets else []

        def build(points, fallback_index: bool) -> list[LandmarkPoint]:
            out: list[LandmarkPoint] = []
            for i, point in enumerate(points):
                visibility = getattr(point, "visibility", None)
                presence = getattr(point, "presence", None)
                out.append(
                    LandmarkPoint(
                        name=(POSE_LANDMARK_NAMES[i] if i < POSE_LANDMARK_COUNT else f"point_{i}"),
                        x=float(point.x),
                        y=float(point.y),
                        z=float(getattr(point, "z", 0.0) or 0.0),
                        visibility=float(visibility) if visibility is not None else None,
                        presence=float(presence) if presence is not None else None,
                        index=i if fallback_index else i,
                    )
                )
            return out

        landmarks = build(raw, True)
        world_landmarks = build(world, True) if world else []
        return PoseFrame(
            detected=True,
            landmarks=landmarks,
            world_landmarks=world_landmarks,
            image_width=width,
            image_height=height,
            frame_index=frame_index,
        )
