# PHYSIO_NOVA AI engine — dataset contract

**Status: no training dataset is present in this repository.**

An exhaustive search of the repo (2026-11-11) found no MobiPhysio data, no videos, no landmark
files and no labels — only this documentation. Every number this pipeline produces today comes
from the **synthetic fixture generator** (`preprocessing/synthetic.py`) and is explicitly flagged
`isFixtureData: true`. Fixture metrics are *pipeline verification*, never clinical results.

This file is the contract a real dataset must satisfy before Stage 5 can train anything real.

---

## 1. Where data lives

Set `DATASET_PATH` (environment variable, or `Settings.DATASET_PATH`) to the dataset root.
The default below is only a placeholder; the directory does not exist yet.

```
ai-engine/datasets/
├── README.md                  # this file
├── .gitignore                 # raw/, processed/, *.npz are never committed
├── fixtures/                  # committed synthetic data for CI (non-clinical)
│   ├── manifest.json
│   └── sequences/*.npz
└── <DATASET_NAME>/            # e.g. mobiphysio/  — git-ignored
    ├── manifest.json          # required: the index described in §3
    ├── raw/                   # original media (videos / frame directories)
    │   └── <subject_id>/<exercise_key>/<clip_id>.mp4
    ├── sequences/             # extracted landmarks, written by preprocessing
    │   └── <clip_id>.npz
    └── processed/             # normalized sequences + feature matrix, written by preprocessing
        ├── sequences/*.npz
        ├── features.npz
        └── report.json
```

Nothing under `<DATASET_NAME>/raw`, `sequences/` or `processed/` is committed. Only
`manifest.json`, `README.md` and `fixtures/` are.

## 2. Obtaining MobiPhysio

MobiPhysio is an external academic dataset. It is **not redistributed by this repository**.
To use it:

1. Obtain it from its published source under its own licence terms.
2. Place (or symlink) it at `$DATASET_PATH`.
3. Write a `manifest.json` conforming to §3 — one `ClipRecord` per clip.
4. Run `python -m preprocessing.pipeline`.

If the dataset's own layout differs, adapt it in a thin loader rather than forking the pipeline;
the pipeline only ever reads `manifest.json`.

## 3. `manifest.json`

```jsonc
{
  "schemaVersion": 1,
  "datasetName": "mobiphysio",
  "source": "https://…  (provenance of the raw data)",
  "root": ".",                       // paths below resolve against the manifest's directory
  "clips": [
    {
      "clipId": "s01_chin_tucks_003", // unique across the dataset
      "subjectId": "s01",             // LEAKAGE KEY — one subject never spans two splits
      "exerciseKey": "chin_tucks",    // class label; must be a key in exercises/catalog/
      "mediaPath": "raw/s01/chin_tucks/003.mp4",   // optional if sequencePath exists
      "sequencePath": "sequences/s01_chin_tucks_003.npz",  // filled after extraction
      "frameCount": 120,
      "fps": 30.0,
      "cameraPosition": "side_left",
      "sha256": "…",                 // of the raw media, for duplicate detection
      "annotationPath": null,        // optional human annotation (per-clip JSON)
      "split": null,                 // "train" | "val" | "test" — written by preprocessing/split.py
      "meta": {}
    }
  ]
}
```

Rules enforced by `preprocessing/validate.py`:

| Code | Severity | Meaning |
|---|---|---|
| `duplicate_clip_id` | error | two clips share `clipId` |
| `duplicate_content` | warning | identical `sha256` seen more than once (likely a copy) |
| `unknown_label` | error | `exerciseKey` not present in the exercise catalog |
| `missing_media_and_sequence` | error | neither `mediaPath` nor `sequencePath` resolves |
| `missing_sequence` | warning (error with `require_sequence=True`) | landmarks not extracted yet |
| `corrupt_sequence` | error | `.npz` unreadable or wrong shape |
| `empty_sequence` | error | zero frames |
| `frame_count_mismatch` | error | manifest `frameCount` ≠ stored sequence length |
| `no_clips` | error | manifest has no clips |
| `unlabeled_subject` | warning | a subject contributes clips of only one class (hurts split balance) |

`ok == false` iff any **error**-severity finding exists. Warnings never block the pipeline.

## 4. Sequence file format (`.npz`)

Written by `preprocessing/sequence.py`, read by everything downstream.

| Key | dtype / shape | Meaning |
|---|---|---|
| `landmarks` | `float32 [T, 33, 3]` | normalized image coords `x,y` in `[0,1]`, `z` depth (m) |
| `visibility` | `float32 [T, 33]` | MediaPipe visibility in `[0,1]`, `0` = not visible |
| `world_landmarks` | `float32 [T, 33, 3]` (optional) | hip-centred metric coords (m) |
| `fps` | `float32 scalar` | frames per second |
| `imageWidth`, `imageHeight` | `int32 scalars` | source resolution |

Landmark index order is `schemas.landmarks.POSE_LANDMARK_NAMES` — 33 points, MediaPipe Pose
layout, no toes and no fingers. Never renumber.

## 5. Label space

The class space is **the exercise catalog**: the ten keys in `exercises/catalog/*.yaml`
(`ankle_alphabet`, `chin_tucks`, `pelvic_tilts`, `pendulum_exercise`, `piriformis_stretch`,
`side_leg_raises`, `straight_leg_raises`, `towel_stretch`, `wall_angels`,
`wrist_extensor_stretch`).

A clip whose `exerciseKey` is not one of those is an **error**, not an "unknown" class — the
pipeline refuses to invent labels the exercise catalog cannot act on. Out-of-catalog movement
belongs in a separate `other/` label only once the engine can act on it.

## 6. Leakage rule

`preprocessing/split.py` groups by `subjectId` by default. **No subject may appear in more than
one of train / val / test.** Frame-level or clip-level random splitting is forbidden: the same
person in two splits inflates accuracy with identity memorisation rather than movement
understanding. `group_by="clip"` exists only for datasets with one clip per subject and is
reported in `report.json` when used.

## 7. What this pipeline does *not* claim

- No metric produced here is clinically validated. Catalog thresholds still carry
  `validation.status = requires_clinical_validation`.
- Fixture metrics (`isFixtureData: true`) prove the code runs, not that the model works.
- `thresholdsValidated` stays `false` in every exported bundle until a qualified
  physiotherapist signs off.
