# Training the movement classifier

Stage 5 of the development roadmap. This document covers the **procedure**;
[`datasets/README.md`](datasets/README.md) covers the **data contract**.

---

## 1. What exists today

| Piece | Module | State |
|---|---|---|
| Dataset contract + layout | `datasets/README.md` | ✅ written |
| Manifest load / save | `preprocessing/manifest.py` | ✅ tested |
| Missing / corrupt / duplicate detection | `preprocessing/validate.py` | ✅ tested |
| Landmark sequence I/O | `preprocessing/sequence.py` | ✅ tested |
| Torso normalization, mirroring | `preprocessing/normalize.py` | ✅ tested |
| Catalog-union feature extraction | `preprocessing/features.py` | ✅ tested |
| Subject-grouped leak-free split | `preprocessing/split.py` | ✅ tested |
| Train-only augmentation | `preprocessing/augment.py` | ✅ tested |
| Synthetic fixture generator | `preprocessing/synthetic.py` | ✅ tested |
| Orchestrated preprocessing pass | `preprocessing/pipeline.py` | ✅ tested |
| Classifier (two backends) | `training/model.py` | ✅ tested |
| Fit / evaluate / export / reload | `training/{train,evaluate,export}.py` | ✅ tested |
| Engine consumption point | `inference/classifier.py` | ✅ tested |
| **Real dataset (MobiPhysio)** | — | ❌ **absent from the repository** |
| **torch sequence model** | — | deliberately not implemented (§6) |

---

## 2. Running it

```bash
# 1. Materialise a fixture dataset (non-clinical, for exercising the pipeline)
python -m preprocessing.synthetic --root datasets/fixtures --subjects 6

# 2. Validate, normalize, extract features, split
python -m preprocessing.pipeline --root datasets/fixtures

# 3. Fit, score train/val/test, export a bundle
python -m training \
  --data datasets/fixtures/processed/features.npz \
  --out  models/movement_classifier \
  --version movement-classifier-0.1.0 \
  --tune-threshold \
  --augment 2
```

Outputs:

```
datasets/fixtures/processed/
├── sequences/<clip_id>.npz   normalized landmark sequences
├── features.npz              X + label/split/subject columns + feature vocabulary
├── manifest.json             splits assigned, sequence paths repointed
└── report.json               validation + split summary + honesty flags

models/movement_classifier/
├── model.joblib              the estimator            (git-ignored)
├── bundle.json               config, metrics, SHA-256 (committed)
└── training_report.json      the full training report (committed)
```

Programmatic use:

```python
from training import TrainConfig, ModelConfig, train, load_bundle

report = train(TrainConfig(
    data_path="datasets/fixtures/processed/features.npz",
    output_dir="models/movement_classifier",
    model=ModelConfig(kind="hist_gradient_boosting", seed=42),
))
print(report.summary())

classifier = load_bundle("models/movement_classifier")
```

---

## 3. The pipeline, step by step

### 3.1 Validation (`preprocessing/validate.py`)

Accumulates findings instead of stopping at the first, so one run reports every
problem. Errors abort the pipeline before any artefact is written:

`duplicate_clip_id`, `unknown_label`, `missing_media_and_sequence`,
`missing_sequence` (when `require_sequence`), `corrupt_sequence`,
`empty_sequence`, `frame_count_mismatch`, `no_clips`.

Warnings never block: `duplicate_content`, `unlabeled_subject`,
`catalog_conflict`.

### 3.2 Splitting (`preprocessing/split.py`)

Groups by `subjectId` and refuses to put one group in two splits — a subject in
both train and test lets the model memorise body proportions instead of
movement. Assignment is seeded and deterministic: groups are shuffled, placed
largest-first, and each goes to the split furthest behind its target fill ratio,
with ties broken by which choice least increases that split's per-label error.

`group_by="clip"` exists for datasets with one clip per subject and emits an
explicit warning that subject isolation is then not guaranteed.

### 3.3 Normalization (`preprocessing/normalize.py`)

Translation and scale are removed using a **sequence-level** reference — the
median of the per-frame mid-hip origins and shoulder-to-hip distances over the
frames where the torso was actually visible. Normalizing per frame would let a
briefly occluded hip rescale that frame and inject artificial motion.

### 3.4 Features (`preprocessing/features.py`)

The classifier must decide *which* exercise before it knows the answer, so the
feature space is the **union** of every angle and distance declared anywhere in
the catalog — never the catalog entry of the clip being classified.

Per clip: temporal statistics of every angle (mean/std/min/max/range/missing),
of every distance (mean/std/range/missing), per-landmark position and range
statistics, plus frame count, mean visibility, visible fraction and mean speed.
**346 columns** for the current ten-exercise catalog.

Angles whose three landmarks were not all visible are `NaN`, and the `missing`
fraction records how often. `NaN` is preserved end to end — the default backend
consumes it natively, because imputing would turn "we could not see this" into a
fabricated measurement.

The catalog declares `knee_extension` for the *left* knee in two files and the
*right* knee in a third. Entries are therefore identified by `(key, points)`
rather than `key`, and an ambiguous key gets a points-qualified column name.
`FeatureSpace.conflicts()` reports it so a human can clean the catalog up.

### 3.5 Augmentation (`preprocessing/augment.py`)

Applied **only** to the training rows, at fit time, from the stored normalized
sequences. Four transforms, all label-preserving: horizontal mirror (with a
left/right landmark swap), coordinate noise, temporal jitter, limb scaling.
Validation and test data are never augmented — tuning against augmented
validation data measures the augmentation, not the model.

### 3.6 Model (`training/model.py`)

| Backend | Why |
|---|---|
| `hist_gradient_boosting` (default) | Handles `NaN` natively; trains in milliseconds on CPU; strong on tabular feature vectors |
| `random_forest` | A structurally different baseline, so a result only one family can produce is not mistaken for a finding |

The label space is fixed at construction to **every catalog label**, not to the
subset present in the training rows. `predict_proba` therefore always has the
same column order, a class absent from training gets probability 0 rather than
shifting the columns, and an inference-time argmax can never be misread as a
different exercise.

`class_weight="balanced"` throughout, so a clip count imbalance between classes
does not silently bias the model toward the common ones.

Early stopping uses sklearn's internal stratified holdout, which happens
**inside** the train partition — it never sees validation or test subjects. It
is disabled automatically when the holdout could not hold one sample per class
(the exact failure sklearn raises otherwise) and the reason is recorded in
`fit.warnings`.

### 3.7 Evaluation (`training/evaluate.py`)

Three numbers that answer three different questions, never conflated:

- **`accuracy` / `macro_f1` / `weighted_f1`** — plain agreement with the held-out
  labels, computed **with no rejection**. A low-confidence guess counts as a
  mistake.
- **`coverage`** — the fraction of predictions that cleared the confidence
  threshold.
- **`selective_accuracy`** — accuracy on the accepted subset only. Reported
  separately because it alone flatters a model that simply refuses hard cases.

When a split has no rows the result carries `accuracy: None`, never `0`.

Threshold tuning (`--tune-threshold`) maximises selective accuracy *subject to* a
coverage floor (`--min-coverage`, default 0.80). Maximising raw accuracy instead
would always choose "never reject anything". The chosen value is recorded in
`bundle.json`; it is a heuristic over one validation split, **not** a clinical
calibration.

### 3.8 Export (`training/export.py`)

`bundle.json` carries the label space, the exact feature vocabulary, the model
configuration, per-split metrics, dataset provenance and a SHA-256 of the
estimator. `load_bundle()` refuses to load a bundle whose recorded hash does not
match the file, so a swapped artefact cannot masquerade as the one that was
evaluated. The hash is also appended to `models/registry.json`.

---

## 4. Reproducibility

- One seed drives splitting, augmentation and fitting (`--seed`, default 42).
- The split partition is read from `features.npz`, never re-derived, so
  preprocessing and training cannot disagree about who was in which split.
- A subject appearing in two splits aborts training outright.
- `test_train_is_reproducible` asserts two runs with the same seed produce
  identical metrics.

---

## 5. Obtaining a real dataset

MobiPhysio is an external academic dataset and is **not redistributed here**.
The expected layout, manifest schema, sequence format, label space and leakage
rule are specified in [`datasets/README.md`](datasets/README.md).

The short version:

1. Obtain it from its published source under its own licence.
2. Point `DATASET_PATH` (or pass `--root`) at it.
3. Write a `manifest.json` with one entry per clip.
4. Run the three commands in §2.

Until then every metric produced by this pipeline comes from
`preprocessing/synthetic.py` and carries `isFixtureData: true`.

---

## 6. Why no torch (yet)

`requirements.txt` documents this in full. In short: the input is a fixed-length
vector of pose statistics, not pixels, so a tabular classifier is the
architecture the data actually justifies — and installing ~2.5 GB to train
nothing would be a technical-justification failure.

**The documented upgrade path** once a real dataset exists and its volume
demands it: a GRU or Transformer over the raw `[T, 33, 3]` landmark tensor,
shipped behind `requirements-ml.txt`. That change would also need an external
validation split for early stopping (sklearn's internal holdout is not usable at
sequence-model scale) and a decision about whether `AnalysisResult` should start
carrying a motion classification — which changes a documented API field and is
therefore a Stage 6/7 call, not a Stage 5 one.

No image backbone: MediaPipe already converts pixels to a 33-point skeleton, and
a CNN trained on this data would learn camera framing and clothing rather than
movement.

---

## 7. Limitations

1. **The dataset is missing.** Every number this pipeline currently produces is
   fixture data. `isFixtureData: true` travels through `report.json`,
   `training_report.json` and `bundle.json` so no downstream consumer can
   forget.
2. **No clinical validation.** `thresholdsValidated: false` and
   `clinicalValidationStatus: "not_validated"` are written into every artefact.
   Changing them is a clinical act, not an engineering one.
3. **`recognitionConfidence` is still `null` in the API.** A trained classifier
   now *exists* and `inference/classifier.py` can consume it, but wiring it into
   `AnalysisResult` changes a documented response field — deferred to Stage 6/7.
4. **Fixture accuracy is meaningless.** The synthetic classes are deliberately
   separable; 100 % on them proves the plumbing works and nothing else.
5. **No per-clip quality gating.** Clips are accepted on structural validity
   alone; a real dataset will need a human review pass.
