# PHYSIO_NOVA — Development Roadmap

> **Created:** 2026-11-11 during the repository audit (Step 1 of the master development prompt).
> This is the forward plan. Current state lives in [`CURRENT_STATUS.md`](CURRENT_STATUS.md);
> persistent handover state in [`MEMORY.md`](MEMORY.md).

---

## ⚠️ Stage-numbering collision — read first

The master prompt numbers its stages **5–10** (5 = dataset/training … 10 = testing/deployment).
`MEMORY.md` already uses a **different** numbering where *Stage 4 = backend* and *Stage 5 = the
AI engine foundation*, which is **already complete and committed** (`465c64b`).

| Master prompt | MEMORY.md equivalent | Status |
|---|---|---|
| Stage 4 (given as complete) | Stages 3–4 backend | ✅ complete |
| *(AI engine foundation — not in master prompt)* | Stage 5 | ✅ complete, committed `465c64b` |
| **Stage 5** dataset + training | *(new)* | ⬜ not started |
| **Stage 6** real-time pose + posture | *(new)* | 🟡 engine complete, UI simulated |
| **Stage 7** engine ↔ backend ↔ frontend | *(new)* | 🟡 REST+WS backend complete, frontend not wired |
| **Stage 8** doctor monitoring + reports | *(new)* | 🟡 backend complete, no live UI |
| **Stage 9** analytics + insights | *(new)* | 🟡 backend complete, frontend mock |
| **Stage 10** testing + optimization + deployment | Tasks F/H | 🟡 unit/API green, no E2E/perf |

**Rule for the rest of this project:** when this roadmap says "Stage N", it means the master
prompt's numbering. Where MEMORY.md's numbering differs, both are named explicitly.

---

## Audit summary (what the repo actually contains)

```
Backend       66 routes, 23 tables, Alembic, WS relay, AI bridge   ✅ tested (34+4)
AI engine     pose → posture → repetition → API → evaluation        ✅ tested (117)
Frontend      31 pages, build green, auth wired                     ⚠️ 22/31 pages read mock data
Real-time UI  SkeletonOverlay hardcoded SVG, ai.service stub        ❌ simulated
WS client     none                                                  ❌ missing
Dataset       MobiPhysio                                             ❌ absent
Training      preprocessing/, training/ = empty __init__.py         ❌ not started
Deployment    compose + migrate step written, never executed         ⚠️ no Docker/PG here
```

**Critical audit findings that shape the plan:**

1. **MobiPhysio does not exist in the repo.** Stage 5 must therefore deliver a complete,
   runnable pipeline plus a documented expected dataset layout — and must **not** claim any
   trained model or metric as clinical truth.
2. **The frontend data layer is almost entirely mock.** Only `auth.service.ts` uses `apiClient`
   with a `DEMO_MODE` gate. `admin/analytics/appointment/doctor/exercise/patient/prescription/
   reports` services return `MOCK_*` unconditionally, and 22 pages import `@/data/mock-data`
   directly. Stage 7/9 must convert these without breaking the demo mode contract.
3. **The backend WS relay trusts the client.** `pose_update` messages carry `repCount`,
   `jointAngles` and `postureAlert` straight from the browser into broadcast + DB. Stage 7 must
   make the engine the source of truth for these values.
4. **`SkeletonOverlay` is decorative** — hardcoded coordinates and literal `ROM: 89°` /
   `Knee: 178°` text. Stage 6 must drive it from real landmark data.
5. **No session pause/resume endpoint**, although `SESSION_PAUSED` exists in the model and the
   frontend store has `pauseSession`/`resumeSession`. Stage 7 adds it.
6. **README.md is stale** — it still documents `backend/{api,core,models,schemas,services,database}`
   (deleted in R-11) and claims PyTorch/Pandas in the AI stack. Stage 10 rewrites it.

---

## Stage 5 — MobiPhysio preprocessing & model training

**Goal:** a functional, reusable training + evaluation pipeline. **Blocker:** dataset absent.

| # | Task | Plan | State |
|---|---|---|---|
| 5.1 | Locate/inspect dataset | Exhaustive search already done: **not present**. Document `DATASET_PATH` expectation | ⬜ |
| 5.2 | Define expected dataset schema | `ai-engine/datasets/README.md` — directory layout, manifest columns, label space, pose format | ⬜ |
| 5.3 | Preprocessing pipeline | `preprocessing/`: manifest loading, missing/corrupt/duplicate detection, MediaPipe pose extraction, coordinate normalization (visibility-gated, mirror-aware), train/val/test split **grouped by subject/video to prevent leakage** | ⬜ |
| 5.4 | Augmentation | joint-space noise, temporal jitter, limb scaling, mirror swap (label-aware) | ⬜ |
| 5.5 | Architecture selection | Landmark-sequence classifier (landmark coords + joint angles → MLP/GRU). Justified by data shape; no image backbone until data volume demands it. **Sklearn baseline first** (already installed), torch optional behind `requirements-ml.txt` | ⬜ |
| 5.6 | Training script | `training/train.py` — reproducible (seeded), config-driven, checkpoints + config saved, early stopping | ⬜ |
| 5.7 | Evaluation | accuracy/precision/recall/F1/confusion matrix + train/val loss curves + `classification_report`; reuse `evaluation/metrics.py` | ⬜ |
| 5.8 | Model loading/inference API | registry + `load_model()`; engine can consume a trained classifier when present | ⬜ |
| 5.9 | Tests | pipeline tests on a **synthetic fixture dataset** (clearly labelled non-clinical) | ⬜ |
| 5.10 | Documentation | training procedure, dataset requirements, limitations, how to obtain MobiPhysio | ⬜ |

**Deliverable:** runnable `preprocess → train → evaluate → export` pipeline. **Honest reporting
rule:** if the dataset is missing, every metric produced is from fixtures and is labelled as such.

---

## Stage 6 — Real-time pose estimation & posture correction

**Goal:** the camera loop actually runs inference and the overlay reflects it.

| # | Task | Plan | State |
|---|---|---|---|
| 6.1 | Frame capture → engine | `use-camera.ts` already streams; add capture loop (throttled, e.g. 5–10 fps) posting to engine via backend | 🟡 engine ready |
| 6.2 | Landmark-driven skeleton | Rewrite `SkeletonOverlay` to render **real** `AnalysisResult.landmarks` (33-point topology already in `schemas/landmarks.py`), highlight deviating joints from `deviations[]` | ❌ hardcoded |
| 6.3 | Live metrics | rep counter / accuracy / phase from engine `repetitionCount`, `overallAccuracy`, `movementPhase` — never local simulation | ❌ simulated |
| 6.4 | Correction feedback | render `feedback[]` + `deviations[].correctionMessage` in `PostureFeedbackPanel` | 🟡 component exists |
| 6.5 | Session controls | start/pause/resume/stop wired to backend session endpoints (needs 7.4) | 🟡 store exists |
| 6.6 | Confidence + error handling | surface `UNCERTAIN`, no-pose warnings, camera denial, engine offline state | 🟡 engine returns them |
| 6.7 | Latency | measure and cap capture rate; avoid per-frame DB writes | ⬜ |

**Rule:** no hardcoded posture results, no randomised rep counts. Anything simulated must be
visually labelled as a simulation.

---

## Stage 7 — AI engine ↔ backend ↔ frontend integration

**Goal:** one real data path from webcam to database and back.

| # | Task | Plan | State |
|---|---|---|---|
| 7.1 | Frontend WS client | new `services/ws-client.ts` (or hook): ticket auth via `POST /sessions/{id}/ws-ticket`, reconnect w/ backoff, heartbeat, cleanup | ❌ missing |
| 7.2 | Frame path | patient page → backend `/api/v1/ai/analyze` (or a slim `/analyze-frame`) → engine → response → UI | 🟡 REST tested |
| 7.3 | **Server-authoritative telemetry** | WS `pose_update` must carry engine output, not client claims; or client sends raw landmarks and the server runs the analysis. Removes the current trust-the-client hole | ❌ trusts client |
| 7.4 | Pause/resume endpoints | `POST /sessions/{id}/pause` + `/resume` using `SESSION_PAUSED` | ❌ missing |
| 7.5 | Session persistence | write `reps_completed`, `accuracy_score`, `posture_stability_score`, `feedback_events` on complete (partially exists) | 🟡 |
| 7.6 | Error/recovery | engine offline → UI degraded state; WS drop → reconnect; session cleanup on disconnect | 🟡 backend has some |
| 7.7 | Authorization | every frame/session request validates patient identity + assignment (already in `ai.py`) | ✅ |

**Deliverable:** frontend camera session → engine → DB → doctor view, with no mock in the path.

---

## Stage 8 — Live doctor monitoring & session reporting

**Goal:** doctors watch authorized patients live and read real reports.

| # | Task | Plan | State |
|---|---|---|---|
| 8.1 | Doctor live view | new page under `app/doctor/patients/[patientId]/` joining the session WS room (backend already authorizes doctors via assignment) | ❌ missing |
| 8.2 | Live metrics | consume `rep_count`, `angle_update`, `posture_feedback`, `session_state` already emitted by the relay | 🟡 backend emits |
| 8.3 | Session history | `GET /patients/{id}/sessions` + `GET /sessions/{id}` exist | ✅ backend |
| 8.4 | Report generation | automatic on `POST /sessions/{id}/complete` | ✅ backend |
| 8.5 | Report content | exercises, reps, duration, posture accuracy, incorrect-movement observations, progress vs previous, areas to improve | 🟡 partial |
| 8.6 | PDF download | `GET /reports/{id}/export?format=pdf` | ✅ backend |
| 8.7 | Doctor reports UI | wire `reports.service.ts` off `MOCK_REPORTS` | ❌ mock |

**Authorization rule:** doctors only see assigned patients — enforced server-side (already is);
the UI must not be the only gate.

---

## Stage 9 — AI analytics & intelligent insights

**Goal:** charts and insights computed from recorded session data.

| # | Task | Plan | State |
|---|---|---|---|
| 9.1 | Analytics service | replace `MOCK_DOCTOR_ANALYTICS`/`MOCK_PATIENT_ANALYTICS` with `GET /analytics/patients/{id}[/daily|/weekly|/monthly]` | ❌ mock |
| 9.2 | Charts | Recharts is installed; wire patient progress, exercise-wise, posture trend, completion, weekly/monthly | 🟡 charts exist on mock |
| 9.3 | Recurring error analysis | derive from `posture_detection_events` + `progress_reports.ai_insights` | ⬜ |
| 9.4 | Improvement/consistency | session-over-session deltas from real reports | ⬜ |
| 9.5 | Insights guardrail | insights cite session ids/counts; **no diagnosis, no prescribing** — doctors keep clinical control | ⬜ |

---

## Stage 10 — Testing, optimization, deployment

| # | Task | Plan | State |
|---|---|---|---|
| 10.1 | E2E suite | Playwright (new dep) covering auth → session → AI → report → analytics | ❌ |
| 10.2 | WS tests | backend already has WS coverage; add frontend reconnect tests | 🟡 |
| 10.3 | Performance | inference latency budget, capture-rate tuning, DB query review (N+1), payload sizes | ⬜ |
| 10.4 | Security review | input validation, authorization matrix, secrets, no PII leakage in WS payloads | 🟡 partially tested |
| 10.5 | Environment config | production `.env` checklist for all three services | ⬜ |
| 10.6 | Deployment docs | compose instructions, AI model deployment requirements, healthchecks | ⚠️ written, unverified |
| 10.7 | **README rewrite** | remove deleted `backend/{api,core,…}` dirs, correct AI stack (no PyTorch claim), add engine run instructions | ❌ stale |
| 10.8 | Real PG + Docker run | **blocked** — no PostgreSQL/Docker in this environment; document, never claim | ⚠️ blocked |
| 10.9 | Completion report | the 12-point report required by the master prompt | ⬜ |

---

## Suggested execution order

```
Stage 5  (self-contained, unblocks 6.3 quality)      ← next
Stage 6  (engine already done; UI is the gap)
Stage 7  (makes 6 real; adds WS client + pause/resume)
Stage 8  (consumes 7)
Stage 9  (consumes 7+8 data)
Stage 10 (wraps everything; README last)
```

Stages 5 and the Stage-7 WS client are independent of each other and can be interleaved if a
blocker appears.

---

## Global constraints carried into every stage

- Preserve existing work; no rewrites without technical justification.
- No placeholder/fake metrics presented as real. Simulations must be labelled.
- Real integration only — every module talks through an implemented interface.
- Inspect dependencies before installing; torch stays out until a training run justifies it.
- Update `MEMORY.md`, `CURRENT_STATUS.md`, `DEVELOPMENT_ROADMAP.md`, `README.md` as work lands.
- Run tests after each major module; fix before moving on.
- **Never claim deployment or clinical validation that has not actually happened.**
