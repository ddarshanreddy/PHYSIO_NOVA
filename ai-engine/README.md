# PHYSIO_NOVA — AI Engine

Pose-based exercise analysis for the PHYSIO_NOVA physiotherapy platform. The
engine takes images or landmarks, measures joint angles, and returns an honest
posture verdict plus repetition counts.

It is a **separate service** from `backend/` on purpose (project decision D2):
heavy CV/ML dependencies must not burden the web tier.

> **Scope, stated plainly.** This engine extends a physiotherapist's reach; it
> does not diagnose, prescribe, or replace one. Every threshold in the shipped
> catalog is a **placeholder awaiting clinical validation**, and every response
> carries `thresholdsValidated: false` until a qualified physiotherapist signs
> the numbers off. No model has been trained in this phase — see
> [What is deliberately missing](#what-is-deliberately-missing).

---

## Quickstart

```bash
cd ai-engine
python -m venv .venv
.venv\Scripts\activate            # Windows; use `source .venv/bin/activate` elsewhere
pip install -r requirements.txt

# Run the tests (no pose model download required for most of them)
pytest -q

# Start the service on port 8010 — the backend's default AI_ENGINE_URL
uvicorn api.app:app --host 127.0.0.1 --port 8010
```

Health check:

```bash
curl http://127.0.0.1:8010/health
```

Configuration lives in `core/config.py::Settings`; copy `.env.example` to `.env`
to override defaults. `POSE_MODEL_VARIANT` selects the official Google bundle
(`lite` 5.5 MB / `full` 9 MB / `heavy` 29 MB), which is downloaded on first use
into `models/` and is **git-ignored**.

---

## Architecture

```
frames (JPEG/PNG)          landmarks (JSON, from the browser WebSocket)
      │                              │
      ▼                              │
pose/landmarker.py                   │   MediaPipe PoseLandmarker (Tasks API)
  PoseEstimator.detect()             │   33 landmarks + visibility
      │                              │
      └────────────┬─────────────────┘
                   ▼
schemas/landmarks.py      PoseFrame  (name-indexed, topology declared here —
                                      mediapipe>=1.0 removed the old constants)
                   ▼
features/angles.py        FrameFeatures  (angles: key -> float|None, distances,
                                          confidence, missing landmarks)
                   ▼
analysis/recognition.py   detect_phase()   → which declared phase are we in?
                   ▼
analysis/posture.py       evaluate_rules() → per-rule CORRECT|INCORRECT|UNCERTAIN
                        aggregate_status() → one verdict for the frame
                   ▼
analysis/repetition.py    update_repetition() → conservative state-machine counter
                   ▼
inference/engine.py       AnalysisResult  (+ inference/state.py session store)
                   ▼
api/routes.py             POST /analyze  (flat JSON — the backend's contract)
                          /api/v1/ai/*   (direct callers)
```

Supporting layers:

| Path | Responsibility |
|---|---|
| `core/` | settings (pydantic-settings, case-sensitive), logging |
| `exercises/` | `schema.py` (declarative exercise config), `registry.py` (YAML load + validation), `catalog/*.yaml`, `id_map.json` |
| `schemas/` | landmark topology, request/response contracts (camelCase, contract §12) |
| `evaluation/` | latency percentiles, label agreement, model fingerprints + registry |
| `preprocessing/`, `datasets/`, `training/`, `models/` | placeholders for the training phase — see below |

### The three-valued verdict

`postureStatus` is `CORRECT | INCORRECT | UNCERTAIN`, and the third value is
not decoration:

| State | Meaning |
|---|---|
| `CORRECT` | measured, inside the configured band |
| `INCORRECT` | measured, **outside** the configured band |
| `UNCERTAIN` | no trustworthy measurement: landmark missing, visibility below the floor, the phase signal fell between bands, **or the criterion cannot be seen by a pose model at all** |

Aggregation: any definite `INCORRECT` wins; otherwise any `UNCERTAIN` wins;
otherwise `CORRECT`. An observation with low confidence is never downgraded
*into* `INCORRECT` — the engine would rather say "I don't know" than tell a
patient their posture is wrong when the camera never saw their hip.

Two consequences worth knowing:

- `overallAccuracy` is the share of **decidable** rules that passed. Rules that
  were `UNCERTAIN` are excluded rather than scored as failures, and if nothing
  was decidable the field is `null` — never `0`.
- `analysis/posture.py` has an explicit rule kind `unobservable`, used by the
  plantar-fasciitis towel curl: MediaPipe has no toe landmarks, so the toe curl
  itself always returns `UNCERTAIN` instead of a fabricated pass.

---

## HTTP API

### `GET /health` — probed by the backend

`backend/app/api/v1/ai.py::_engine_health()` calls `GET {AI_ENGINE_URL}/health`
with a 2 s timeout and treats HTTP 200 as "reachable".

```json
{
  "status": "ready",
  "modelVersion": "pose-landmarker-full-0.1.0",
  "engineVersion": "0.1.0",
  "poseModelLoaded": false,
  "poseModelPath": ".../models/pose_landmarker_full.task",
  "poseModelVariant": "full",
  "exerciseCount": 10,
  "uptimeSeconds": 12.5,
  "device": "cpu",
  "detail": null
}
```

`status` is `degraded` (not `offline`) when the catalog failed to load or the
pose model reported an error — the service still answers, but honestly flags
itself. The pose model is loaded lazily on first analysis, so
`poseModelLoaded` is `false` right after boot and `true` once something has been
analysed.

### `POST /analyze` — the backend's call

Multipart, exactly as `backend/app/api/v1/ai.py` sends it:

| Part | Type | Required |
|---|---|---|
| `frames` (repeatable) or `frame` | file | yes (1–10) |
| `exerciseId` | form field | yes |
| `sessionId` | form field | no |
| `exerciseKey` | form field | no — stable catalog key, for direct callers |

The response is the **flat** `AnalysisResult`. It is deliberately not wrapped:
the backend does `output = resp.json()` and nests that body verbatim as
`{ "success": true, "data": { "analysis": <output> }, "timestamp": … }` — the
same `resource("<name>", …)` envelope every other single-resource endpoint
uses (`data.user`, `data.exercise`, `data.session`). A wrapper here would
therefore surface as `data.analysis.result.*` on the frontend.

```jsonc
{
  "exerciseId": "9b2f6a1c-...",
  "exerciseKey": "chin_tucks",
  "exerciseRecognized": true,
  "detectedExercise": "Chin Tucks",
  "recognitionConfidence": null,          // no classifier in use — never invented
  "sessionId": "22222222-...",
  "landmarks": [ /* 33 LandmarkPoint */ ],
  "landmarkConfidence": 0.94,
  "jointAngles": [
    {
      "joint": "cervical",
      "currentAngle": 170.0,
      "targetAngleMin": 160.0,
      "targetAngleMax": 176.0,
      "isOptimal": true,
      "confidence": 0.95,
      "angleKey": "cervical_alignment"
    }
  ],
  "movementPhase": { "phase": "neutral", "description": "…", "confidence": 0.95 },
  "repetitionCount": 0,
  "postureStatus": "CORRECT",
  "deviations": [],
  "correctionMessage": null,
  "feedback": ["Good chin tuck — keep the movement smooth and small."],
  "overallAccuracy": 100.0,               // null when nothing was decidable
  "overallConfidence": 0.94,
  "modelVersion": "pose-landmarker-full-0.1.0",
  "processingLatencyMs": 41.2,
  "thresholdsValidated": false,
  "timestamp": "2026-11-11T…",
  "warnings": ["Configured thresholds are placeholders …"]
}
```

Status codes (chosen to match how the backend interprets them — `>=400` becomes
its 422, `>=500` becomes its 503):

| Code | When |
|---|---|
| 200 | any well-formed analysis, **including** `exerciseRecognized: false` (the backend must be able to persist the attempt) |
| 413 | frame over `MAX_FRAME_BYTES` (10 MB) |
| 422 | no frames, >10 frames, undecodable image, invalid base64, empty body |
| 503 | pose model could not be loaded/downloaded |

### `/api/v1/ai/*` — direct callers

| Method | Path | Body → Response |
|---|---|---|
| `GET` | `/api/v1/ai/health` | → `HealthResponse` (same as `/health`) |
| `GET` | `/api/v1/ai/exercises` | → `{ exercises: ExerciseSummary[], total: 10 }` |
| `POST` | `/api/v1/ai/analyze-frame` | `AnalyzeFrameRequest` (base64 image) → `AnalysisResult` |
| `POST` | `/api/v1/ai/analyze-landmarks` | `AnalyzeLandmarksRequest` (≤64 landmarks) → `AnalysisResult` |
| `POST` | `/api/v1/ai/session/analyze` | `SessionAnalyzeRequest` (1–64 frames) → `AnalysisResult` |

Example — landmark analysis, no image needed (this is the path the frontend
WebSocket relay can use, since it already runs pose estimation in-browser):

```bash
curl -X POST http://127.0.0.1:8010/api/v1/ai/analyze-landmarks \
  -H "Content-Type: application/json" \
  -d '{"exerciseKey":"chin_tucks","landmarks":[
        {"name":"nose",           "x":0.6895, "y":0.066, "visibility":0.95},
        {"name":"left_ear",       "x":0.5695, "y":0.006, "visibility":0.95},
        {"name":"right_ear",      "x":0.4695, "y":0.020, "visibility":0.95},
        {"name":"left_shoulder",  "x":0.5000, "y":0.400, "visibility":0.95},
        {"name":"right_shoulder", "x":0.4400, "y":0.420, "visibility":0.95},
        {"name":"left_hip",       "x":0.5000, "y":0.800, "visibility":0.95}]}' \
  | python -m json.tool
```

(all 6 landmarks `chin_tucks` requires are present, so the verdict is
`"postureStatus": "CORRECT"` with `"movementPhase": {"phase": "neutral"}` and
`"overallAccuracy": 100.0`)

---

## Exercise catalog

Ten exercises, one YAML file each in `exercises/catalog/`, matching the ten
condition/exercise pairs `backend/app/seed.py` writes. Editing a threshold means
editing YAML, not code — and every file carries a header comment stating which
numbers still need clinical sign-off.

| Engine key | Condition (backend) | Exercise (backend) | Repetitions |
|---|---|---|---|
| `chin_tucks` | Cervical strain | Chin Tucks | counted |
| `pelvic_tilts` | Lower back pain | Pelvic Tilts | counted |
| `straight_leg_raises` | Patellofemoral pain syndrome | Straight Leg Raises | counted |
| `pendulum_exercise` | Frozen shoulder | Pendulum Exercises | counted |
| `ankle_alphabet` | Ankle sprain | Ankle Alphabet | **not counted** |
| `wrist_extensor_stretch` | Tennis elbow | Wrist Extensor Stretch | **not counted** |
| `piriformis_stretch` | Sciatica | Piriformis Stretch | **not counted** |
| `wall_angels` | Upper cross syndrome | Wall Angels | counted |
| `towel_stretch` | Plantar fasciitis | Towel Curl Stretch | **not counted** |
| `side_leg_raises` | Hip pain | Side-Lying Leg Raises | counted |

Each file declares: required/optional landmarks, camera position, angle and
distance specs with target bands, movement phases, a repetition strategy, posture
rules (with severity + patient-facing messages), confidence floors, feedback
text, safety notes, and a `validation` block.

A rule's shape:

```yaml
- rule_id: forward_head_posture
  description: Head should not drift forward of the shoulder line.
  joint: cervical
  kind: angle_range          # angle_range | distance_range | visibility | unobservable
  angle_key: cervical_alignment
  phase: any                 # or a declared phase key
  min: 160.0
  max: 185.0
  severity: low              # low | medium | high
  deviation_message: Your head is drifting forward.
  correction_message: Stack your ear over your shoulder and lengthen the back of your neck.
```

### `exercises/id_map.json`

The backend's `Exercise.id` is a **database-generated UUID** that differs per
environment, so the engine cannot hardcode it. Lookup order is:

1. `exerciseId` matches a catalog `key` directly (`chin_tucks`);
2. `exerciseId` is found in `id_map.json`;
3. unresolved → `exerciseRecognized: false` and an `UNCERTAIN` verdict. Never a
   guess.

The file therefore ships effectively empty. **After seeding the backend, populate
it** by reading the `exercises` table:

```json
{ "<Exercise.id uuid>": "chin_tucks" }
```

Until then, the backend's `POST /api/v1/ai/analyze` returns
`exerciseRecognized: false` for every request — by design, and it is a two-minute
job to fix. Entries whose value is not a known catalog key are ignored, so a
stale map can never crash an analysis.

---

## Backend integration contract

Things that must stay in sync, verified by `tests/test_api.py` and a live
checklist:

| Engine | Backend (`app/api/v1/ai.py`) |
|---|---|
| listens on `PORT=8010` | `AI_ENGINE_URL` default `http://localhost:8010` |
| `GET /health` → 200 | `_engine_health()` treats 200 as reachable |
| `GET /health` → `modelVersion` | surfaced as the backend's own `modelVersion` |
| `POST /analyze` accepts `frames` + `exerciseId` + `sessionId` | exact field names it sends |
| flat `AnalysisResult` JSON | nested verbatim as `data.analysis` via `resource("analysis", output)` |
| 200 for well-formed results | lets the backend persist `AIAnalysisRecord` |
| `>=500` on model failure | mapped to backend 503 `ai_offline` |
| `MAX_FRAMES_PER_REQUEST=10`, `MAX_FRAME_BYTES=10 MB` | `MAX_FRAMES=10`, `storage.read_upload` image cap |

Also: the backend reports `ready` only when **its own** `AI_MODEL_VERSION` is not
`"unset"`. Set `AI_MODEL_VERSION` (backend) and `MODEL_VERSION` (engine) to the
same string, or the health probe will read `degraded` even though everything works.

---

## Evaluation & model provenance

`evaluation/metrics.py`:

- `summarize_latencies()` — count / mean / p50 / p95 / max, nearest-rank
  percentiles (never interpolates below an observed sample).
- `evaluate_labels()` — confusion matrix, per-label precision/recall and
  `classification_report` for comparing engine verdicts against a human
  reviewer's labels. An empty set yields `accuracy: None`, not `0`.
- `fingerprint_model()` / `ModelRegistry` — SHA-256 of whichever `.task` bundle
  is actually deployed, written to `models/registry.json` (committed; the bundle
  itself is not). Without the hash, "we evaluated model X" is unverifiable.

---

## Testing

```bash
pytest -q          # 117 tests, ~6 s
```

Most tests drive the pipeline from **synthetic landmark sets with hand-verified
angles**, so posture/phase/repetition/HTTP behaviour is covered without running
MediaPipe. One integration test runs the real `PoseLandmarker` on a blank frame
and asserts the answer is *"no person detected"* rather than a posture verdict.

Deliberate failure modes covered: unresolved exercise id, no pose in frame,
missing landmarks, low visibility, phase between bands, oversized/undecodable
frame, >10 frames, repetition travel too small, repetition too fast, session
reuse for a different exercise, expired/evicted session state, broken catalog.

---

## What is deliberately missing

These are absences, not oversights — each is a decision with a reason:

1. **No trained model.** No exercise has been classified from motion, so
   exercise recognition is *identity-based* (`exerciseId` / `exerciseKey`
   mapping) and `recognitionConfidence` is always `null`. Installing torch to
   train nothing would be a technical-justification failure.
2. **No clinical thresholds.** Every band is a geometrically plausible
   placeholder. `validation.status: requires_clinical_validation` and
   `thresholdsValidated: false` everywhere; changing that is a clinical act, not
   an engineering one.
3. **No `id_map.json` entries** until the backend has been seeded once (above).
4. **No PostgreSQL verification.** Not an engine concern — see the project's
   outstanding Stage 4 items.
5. **`preprocessing/`, `datasets/`, `training/`** are empty scaffolding for the
   training phase. Their `__init__.py` docstrings describe the intended contract.
6. **Toe/finger resolution.** MediaPipe's 33-point topology has no toe
   landmarks; exercises needing them declare `kind: unobservable` rather than
   approximating.

---

## Repository hygiene

`.venv/`, `models/*.task`, `datasets/`, `.env` and pytest caches are all
git-ignored (see `.gitignore`). **Never commit model bundles or datasets** —
they are re-downloadable, and `models/registry.json` carries the hash instead.
