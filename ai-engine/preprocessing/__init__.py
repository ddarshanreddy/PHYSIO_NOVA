"""Module C — dataset preprocessing.

    manifest.json
        -> validate      (preprocessing.validate)
        -> split         (preprocessing.split)      leak-free, grouped by subject
        -> normalize     (preprocessing.normalize)  torso-centric, mirror-aware
        -> features      (preprocessing.features)   catalog-union vocabulary
        -> processed/{sequences,features.npz,manifest.json,report.json}

``preprocessing.synthetic`` generates a clearly-labelled non-clinical fixture
dataset so every step above can be exercised before MobiPhysio is obtained.
"""

from __future__ import annotations

from preprocessing.manifest import ClipRecord, DatasetManifest, ManifestError
from preprocessing.sequence import SequenceData, SequenceError, load_sequence, write_sequence
from preprocessing.split import SplitConfig, SplitError, SplitSummary, split_manifest
from preprocessing.validate import Finding, ValidationReport, validate_dataset

__all__ = [
    "ClipRecord",
    "DatasetManifest",
    "ManifestError",
    "SequenceData",
    "SequenceError",
    "load_sequence",
    "write_sequence",
    "SplitConfig",
    "SplitError",
    "SplitSummary",
    "split_manifest",
    "Finding",
    "ValidationReport",
    "validate_dataset",
]
