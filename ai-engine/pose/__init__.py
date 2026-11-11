"""Module A — pose estimation.

Wraps the MediaPipe **Tasks** `PoseLandmarker` behind a small, testable
interface. The model is loaded lazily so the service can start (and answer
`/health`) without a model bundle present.
"""

from pose.landmarker import PoseEstimator, PoseEstimatorError, decode_frame, encode_frame

__all__ = ["PoseEstimator", "PoseEstimatorError", "decode_frame", "encode_frame"]
