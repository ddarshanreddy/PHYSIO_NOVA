# AI Engine — Current Status

**Snapshot:** 2026-11-11 · **Stage:** foundation COMPLETE, verified · **Next:** id_map population + clinical threshold sign-off + (separately) training.

For the full project picture see `../MEMORY.md`. For how to run and the wire
contracts see `README.md` in this directory.

---

## Verified working

| Check | Result |
|---|---|
| `pip install -r requirements.txt` (`.venv`, Python **3.13.2**) | exit **0** |
| `pytest -q` | **117 passed, 0 failed** (~6 s) |
| boot `uvicorn api.app:app --port 8010` | starts, answers in <5 s |
| `GET /health` | 200, `status: ready`, `exerciseCount: 10`, `poseModelLoaded: false` → `true` after first analysis |
| `GET /api/v1/ai/exercises` | 200, `total: 10`, every `thresholdsValidated: false` |
| `POST /analyze` (multipart, `frames` + `exerciseId` + `sessionId`) | 200, **flat** `AnalysisResult` with `jointAngles` / `overallAccuracy` / `feedback` |
| `POST /api/v1/ai/analyze-landmarks` | 200, `postureStatus: CORRECT`, `movementPhase: neutral`, `overallAccuracy: 100.0` |
| pose model | official `pose_landmarker_full.task` (9.0 MB) downloaded to `models/` (git-ignored) |
| catalog ↔ backend seed | all **10** `(Condition.name, Exercise.title)` pairs resolve |
| **backend ↔ engine round trip** | `backend/tests/test_ai_engine_integration.py` — 4 tests green against a live engine: health probe, multipart `POST /api/v1/ai/analyze` → `data.analysis.*`, `AIAnalysisRecord` persisted, non-image rejected 422 before MediaPipe. Skips cleanly when no engine is up |

A repeatable live checklist lives at
`%TEMP%\opencode\verify_engine.py` — it boots the service and asserts 29
contract points (delete it freely; it is outside the repo).

---

## What exists

```
core/         config (pydantic-settings), logging
pose/         MediaPipe PoseLandmarker wrapper (Tasks API, lazy load, atomic download)
features/     pure geometry + FeatureExtractor (angles become None when unreliable)
exercises/    declarative schema + YAML registry + id_map.json + catalog/ (10 files)
schemas/      33-landmark topology, camelCase request/response contracts (§12)
analysis/     recognition (identity + phase), posture rules, repetition state machine
inference/    AnalysisEngine orchestration + TTL/capped SessionStore
api/          FastAPI app factory; POST /analyze (backend contract) + /api/v1/ai/*
evaluation/   latency percentiles, label agreement, SHA-256 model registry
tests/        117 tests
```

Design invariants worth preserving:

- **Three-valued verdicts.** `CORRECT | INCORRECT | UNCERTAIN`; low-confidence or
  unobservable evidence is never reported as `INCORRECT`.
- **`overallAccuracy` is null when nothing was decidable**, never `0`.
- **`recognitionConfidence` is always null** — there is no motion classifier.
- **Every threshold is a placeholder**; `thresholdsValidated: false` everywhere.
- **HTTP 200 for a well-formed but unrecognized analysis**, because the backend
  must be able to persist the attempt (`AIAnalysisRecord`).

---

## Outstanding (in priority order)

1. **Populate `exercises/id_map.json`** after the backend has been seeded.
   Until then every backend-driven `POST /analyze` returns
   `exerciseRecognized: false` — correct behaviour, but useless to patients.
   Two-minute job, documented in `README.md`.

2. **Clinical threshold sign-off.** All 10 catalog files carry
   `validation.status: requires_clinical_validation`. Replacing the placeholders
   is a clinical act; the field and the `thresholdsValidated` response flag are
   the mechanism.

3. **Set the backend's `AI_MODEL_VERSION`.** It defaults to `"unset"`
   (`app/core/config.py:86`), and `_engine_health()` reports `ready` only when
   it is *not* `"unset"` — so `GET /api/v1/ai/health` reads `degraded` even with a
   perfectly healthy engine. Set `AI_MODEL_VERSION` (backend) and `MODEL_VERSION`
   (engine, default `pose-landmarker-full-0.1.0`) to the **same string**.
   We deliberately did *not* change the backend default: it is a sentinel meaning
   "no model has been deployed yet", not a missing config key.

4. **Training phase** — `preprocessing/`, `datasets/`, `training/` are empty
   scaffolding on purpose. `requirements-ml.txt` (torch etc.) is deferred until
   an architecture is chosen; no dataset has been collected.

5. **Open-set exercise recognition.** Recognition is identity-based
   (`exerciseId`/`exerciseKey`). Inferring the exercise *from motion* requires
   item 4.

6. **Toe/finger resolution.** MediaPipe's 33-point topology has no toes, so the
   towel curl declares `kind: unobservable` and returns `UNCERTAIN`. A foot/toe
   keypoint model is needed to score it objectively.

---

## Notes for whoever picks this up

- Run everything from `ai-engine/` with `.venv\Scripts\python.exe`; package
  imports (`core`, `schemas`, …) are top-level, so `pythonpath = .` is set in
  `pytest.ini`.
- Backend contract source of truth: `backend/app/api/v1/ai.py` (not the prose in
  the contract doc) — the **engine body** must stay flat. The backend then nests
  it as `data.analysis.*` through `resource("analysis", …)`, the same envelope as
  `data.user` / `data.exercise`. (The contract doc §12 previously showed it flat;
  it was corrected — R-26 in `MEMORY.md`.)
- `models/*.task` and `.env` are git-ignored; `models/registry.json` (written by
  `evaluation/metrics.py`) is meant to be committed.
- Nothing here has been committed to git yet — the repo-wide R-1 issue applies
  to `ai-engine/` too.
