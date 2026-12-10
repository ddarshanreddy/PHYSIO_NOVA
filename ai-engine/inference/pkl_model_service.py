"""Trained PKL model integration service for PHYSIO_NOVA.

Loads the user-trained ``PHYSIONOVA_Model.pkl`` artifact once, inspects its
``model`` (sklearn Pipeline), ``label_encoder``, and ``feature_columns`` (33
clinical + kinematic features), and maps live MediaPipe Pose landmarks +
session context into the exact feature order expected by the model.

Unobservable clinical / sensor features (e.g. EMG, heart rate, pain score)
are passed as ``NaN`` so the pipeline's fitted ``SimpleImputer`` handles them
honestly without fabricating sensor values.
"""

from __future__ import annotations

import pickle
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from core.logging import get_logger
from features.angles import angle_deg
from schemas.landmarks import LandmarkPoint, PoseFrame

log = get_logger("pkl_model")

__all__ = ["PKLModelService", "PKLPrediction", "KINEMATIC_FEATURES", "SESSION_FEATURES"]

# Features that can be computed directly from MediaPipe Pose landmarks
KINEMATIC_FEATURES = {
    "neck_rotation_angle",
    "shoulder_flexion_angle",
    "shoulder_abduction_angle",
    "elbow_flexion_angle",
    "wrist_flexion_angle",
    "trunk_flexion_angle",
    "trunk_rotation_angle",
    "hip_flexion_angle",
    "hip_abduction_angle",
    "knee_flexion_angle",
    "knee_extension_deficit",
    "ankle_dorsiflexion_angle",
    "movement_speed_deg_per_sec",
}

# Features derived from live session & biomechanical evaluation
SESSION_FEATURES = {
    "repetitions",
    "sets",
    "session_duration_sec",
    "posture_score",
    "form_accuracy_score",
    "compensation_detected",
}


@dataclass
class PKLPrediction:
    predicted_exercise: str
    confidence: float
    top_predictions: List[Dict[str, Any]] = field(default_factory=list)
    observable_features_count: int = 0
    total_features_count: int = 33


class PKLModelService:
    """Thread-safe wrapper around ``PHYSIONOVA_Model.pkl``."""

    def __init__(self, model_path: Path | str) -> None:
        self.model_path = Path(model_path)
        self._loaded = False
        self._load_error: Optional[str] = None
        self._model: Any = None
        self._label_encoder: Any = None
        self._feature_columns: List[str] = []
        self._classes: List[str] = []
        self._project_name: str = "PHYSIONOVA"
        self._model_name: str = "PHYSIONOVA_Model"
        self._estimator_type: str = "unknown"

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @property
    def load_error(self) -> Optional[str]:
        return self._load_error

    @property
    def feature_columns(self) -> List[str]:
        return list(self._feature_columns)

    @property
    def classes(self) -> List[str]:
        return list(self._classes)

    def load(self) -> bool:
        """Load the PKL artifact once. Returns True on success."""
        if self._loaded:
            return True
        if not self.model_path.exists():
            self._load_error = f"PKL model file not found at {self.model_path}"
            log.warning(self._load_error)
            return False

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                with open(self.model_path, "rb") as fh:
                    artifact = pickle.load(fh)

            if not isinstance(artifact, dict) or "model" not in artifact:
                raise ValueError(
                    "Invalid PKL artifact: expected dict containing 'model', 'label_encoder', 'feature_columns'"
                )

            model = artifact["model"]
            label_encoder = artifact.get("label_encoder")
            feature_columns = list(artifact.get("feature_columns") or [])
            if not feature_columns and hasattr(model, "feature_names_in_"):
                feature_columns = list(model.feature_names_in_)

            # Compatibility shim for scikit-learn 1.6.x -> 1.9.x SimpleImputer
            if hasattr(model, "named_steps") and "imputer" in model.named_steps:
                imp = model.named_steps["imputer"]
                if not hasattr(imp, "_fill_dtype") and hasattr(imp, "_fit_dtype"):
                    imp._fill_dtype = imp._fit_dtype

            self._model = model
            self._label_encoder = label_encoder
            self._feature_columns = feature_columns
            self._project_name = str(artifact.get("project_name", "PHYSIONOVA"))
            self._model_name = str(artifact.get("model_name", "Best ML Model"))
            self._estimator_type = (
                type(model.named_steps["classifier"]).__name__
                if hasattr(model, "named_steps") and "classifier" in model.named_steps
                else type(model).__name__
            )
            if label_encoder is not None and hasattr(label_encoder, "classes_"):
                self._classes = [str(c) for c in label_encoder.classes_]
            elif hasattr(model, "classes_"):
                self._classes = [str(c) for c in model.classes_]

            self._loaded = True
            self._load_error = None
            log.info(
                "Loaded %s (%s) with %d features and %d classes",
                self.model_path.name,
                self._estimator_type,
                len(self._feature_columns),
                len(self._classes),
            )
            return True
        except Exception as exc:
            self._load_error = f"Failed to load PKL model: {exc}"
            log.error(self._load_error)
            return False

    def extract_feature_row(
        self,
        frame: PoseFrame,
        *,
        min_visibility: float = 0.45,
        repetitions: Optional[int] = None,
        sets: Optional[int] = None,
        session_duration_sec: Optional[float] = None,
        movement_speed_deg_per_sec: Optional[float] = None,
        posture_score: Optional[float] = None,
        compensation_detected: Optional[bool] = None,
        patient_context: Optional[Dict[str, float]] = None,
    ) -> Dict[str, float]:
        """Compute a 33-feature dict aligned with ``self._feature_columns``."""
        by_name: Dict[str, LandmarkPoint] = {lm.name: lm for lm in frame.landmarks}

        def _vis(name: str) -> Optional[LandmarkPoint]:
            pt = by_name.get(name)
            if pt is None:
                return None
            if pt.visibility is not None and pt.visibility < min_visibility:
                return None
            return pt

        def _ang(a_name: str, b_name: str, c_name: str) -> float:
            a, b, c = _vis(a_name), _vis(b_name), _vis(c_name)
            if a is None or b is None or c is None:
                return float("nan")
            val = angle_deg(a, b, c)
            return float(val) if val > 1e-6 else float("nan")

        def _side_ang(
            left_pts: tuple[str, str, str],
            right_pts: tuple[str, str, str],
        ) -> float:
            l_val = _ang(*left_pts)
            r_val = _ang(*right_pts)
            vals = [v for v in (l_val, r_val) if not np.isnan(v)]
            if not vals:
                return float("nan")
            return float(max(vals))

        # Joint angles matching the PKL feature vocabulary
        shoulder_flex = _side_ang(
            ("left_hip", "left_shoulder", "left_elbow"),
            ("right_hip", "right_shoulder", "right_elbow"),
        )
        shoulder_abd = _side_ang(
            ("left_hip", "left_shoulder", "left_wrist"),
            ("right_hip", "right_shoulder", "right_wrist"),
        )
        elbow_flex = _side_ang(
            ("left_shoulder", "left_elbow", "left_wrist"),
            ("right_shoulder", "right_elbow", "right_wrist"),
        )
        wrist_flex = _side_ang(
            ("left_elbow", "left_wrist", "left_index"),
            ("right_elbow", "right_wrist", "right_index"),
        )
        hip_flex = _side_ang(
            ("left_shoulder", "left_hip", "left_knee"),
            ("right_shoulder", "right_hip", "right_knee"),
        )
        hip_abd = _side_ang(
            ("right_hip", "left_hip", "left_knee"),
            ("left_hip", "right_hip", "right_knee"),
        )
        knee_flex = _side_ang(
            ("left_hip", "left_knee", "left_ankle"),
            ("right_hip", "right_knee", "right_ankle"),
        )
        knee_ext_deficit = (
            max(0.0, 180.0 - knee_flex) if not np.isnan(knee_flex) else float("nan")
        )
        ankle_dorsi = _side_ang(
            ("left_knee", "left_ankle", "left_foot_index"),
            ("right_knee", "right_ankle", "right_foot_index"),
        )
        trunk_flex = hip_flex  # shoulder-hip-knee proxy

        # Neck rotation / alignment proxy from nose, ear, shoulder
        neck_rot = _side_ang(
            ("nose", "left_ear", "left_shoulder"),
            ("nose", "right_ear", "right_shoulder"),
        )

        # Trunk rotation proxy from shoulder width vs hip width asymmetry
        ls, rs = _vis("left_shoulder"), _vis("right_shoulder")
        lh, rh = _vis("left_hip"), _vis("right_hip")
        if ls and rs and lh and rh:
            s_dx = abs(ls.x - rs.x)
            h_dx = abs(lh.x - rh.x)
            trunk_rot = float(abs(s_dx - h_dx) * 90.0)
        else:
            trunk_rot = float("nan")

        computed: Dict[str, float] = {
            "neck_rotation_angle": neck_rot,
            "shoulder_flexion_angle": shoulder_flex,
            "shoulder_abduction_angle": shoulder_abd,
            "elbow_flexion_angle": elbow_flex,
            "wrist_flexion_angle": wrist_flex,
            "trunk_flexion_angle": trunk_flex,
            "trunk_rotation_angle": trunk_rot,
            "hip_flexion_angle": hip_flex,
            "hip_abduction_angle": hip_abd,
            "knee_flexion_angle": knee_flex,
            "knee_extension_deficit": knee_ext_deficit,
            "ankle_dorsiflexion_angle": ankle_dorsi,
            "movement_speed_deg_per_sec": (
                float(movement_speed_deg_per_sec)
                if movement_speed_deg_per_sec is not None
                else float("nan")
            ),
            "repetitions": float(repetitions) if repetitions is not None else float("nan"),
            "sets": float(sets) if sets is not None else float("nan"),
            "session_duration_sec": (
                float(session_duration_sec)
                if session_duration_sec is not None
                else float("nan")
            ),
            "posture_score": float(posture_score) if posture_score is not None else float("nan"),
            "form_accuracy_score": (
                float(posture_score) if posture_score is not None else float("nan")
            ),
            "compensation_detected": (
                (1.0 if compensation_detected else 0.0)
                if compensation_detected is not None
                else float("nan")
            ),
        }

        if patient_context:
            for k, v in patient_context.items():
                if k in self._feature_columns and v is not None:
                    computed[k] = float(v)

        row: Dict[str, float] = {}
        for col in self._feature_columns:
            row[col] = computed.get(col, float("nan"))
        return row

    def predict(
        self,
        frame: PoseFrame,
        *,
        min_visibility: float = 0.45,
        repetitions: Optional[int] = None,
        sets: Optional[int] = None,
        session_duration_sec: Optional[float] = None,
        movement_speed_deg_per_sec: Optional[float] = None,
        posture_score: Optional[float] = None,
        compensation_detected: Optional[bool] = None,
        patient_context: Optional[Dict[str, float]] = None,
    ) -> Optional[PKLPrediction]:
        """Run exercise classification on one PoseFrame."""
        if not self.load():
            return None

        row = self.extract_feature_row(
            frame,
            min_visibility=min_visibility,
            repetitions=repetitions,
            sets=sets,
            session_duration_sec=session_duration_sec,
            movement_speed_deg_per_sec=movement_speed_deg_per_sec,
            posture_score=posture_score,
            compensation_detected=compensation_detected,
            patient_context=patient_context,
        )
        observable_count = sum(1 for v in row.values() if not np.isnan(v))
        if observable_count == 0:
            return None

        df = pd.DataFrame([[row[c] for c in self._feature_columns]], columns=self._feature_columns)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            pred_idx = self._model.predict(df)[0]
            proba = self._model.predict_proba(df)[0]

        if self._label_encoder is not None:
            predicted_label = str(self._label_encoder.inverse_transform([pred_idx])[0])
            class_labels = [str(c) for c in self._label_encoder.classes_]
        else:
            predicted_label = str(pred_idx)
            class_labels = [str(c) for c in self._model.classes_]

        probs = [float(p) for p in proba]
        max_conf = max(probs) if probs else 0.0
        ranked = sorted(
            zip(class_labels, probs),
            key=lambda item: item[1],
            reverse=True,
        )[:3]

        return PKLPrediction(
            predicted_exercise=predicted_label,
            confidence=round(max_conf, 4),
            top_predictions=[
                {"exercise": label, "confidence": round(conf, 4)}
                for label, conf in ranked
            ],
            observable_features_count=observable_count,
            total_features_count=len(self._feature_columns),
        )

    def info(self) -> Dict[str, Any]:
        """Return model metadata & feature breakdown for ML reporting."""
        loaded = self.load()
        kinematic_cols = [c for c in self._feature_columns if c in KINEMATIC_FEATURES]
        session_cols = [c for c in self._feature_columns if c in SESSION_FEATURES]
        imputed_cols = [
            c
            for c in self._feature_columns
            if c not in KINEMATIC_FEATURES and c not in SESSION_FEATURES
        ]
        return {
            "loaded": loaded,
            "modelPath": str(self.model_path),
            "projectName": self._project_name,
            "modelName": self._model_name,
            "estimatorType": self._estimator_type,
            "classes": self._classes,
            "classCount": len(self._classes),
            "featureColumns": self._feature_columns,
            "featureCount": len(self._feature_columns),
            "kinematicFeatures": kinematic_cols,
            "sessionFeatures": session_cols,
            "imputedClinicalFeatures": imputed_cols,
            "loadError": self._load_error,
            "note": (
                "PHYSIONOVA_Model.pkl classifies 14 exercise types from 33 clinical + "
                "kinematic features. Live GREEN/RED posture correctness is evaluated "
                "separately by the exercise-specific biomechanical rule engine."
            ),
        }
