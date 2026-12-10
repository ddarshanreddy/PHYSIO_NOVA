# PHYSIO_NOVA — Current Status

> **Snapshot: 2026-11-11 (post-audit).** This is the repository-level status document.
> The AI engine has its own detailed snapshot at [`ai-engine/CURRENT_STATUS.md`](ai-engine/CURRENT_STATUS.md).
> Persistent handover state lives in [`MEMORY.md`](MEMORY.md); forward plan in [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md).

---

## Honest status at a glance

| Layer | State | Evidence |
|---|---|---|
| **Backend API** | ✅ **Complete** | 66 routes; `pytest -q` → **34 passed, 4 skipped** (engine-dependent tests skip when no engine runs) |
| **Database** | ✅ **Complete** | 23 tables / 23 model classes; Alembic head `5d9f8efcefca`; `check_migration_order.py` exit 0 (0 misordered FKs) |
| **AI engine** | ✅ **Complete** | pose → features → 3-valued posture → phase → repetition → FastAPI; `pytest -q` → **117 passed**; live 29-point contract check green |
| **Engine ↔ backend** | ✅ **Complete** | `backend/tests/test_ai_engine_integration.py` runs the real multipart round trip (skips when engine down) |
| **Frontend build** | ✅ **Green** | `type-check` 0 · `lint` 0 (5 warnings) · `build` 0 |
| **Frontend data layer** | ⚠️ **Mock-driven** | 22 of 31 pages import `@/data/mock-data` directly; only `auth.service.ts` and `api-client.ts` are live |
| **Real-time pose UI** | ⚠️ **Simulated** | `SkeletonOverlay` is a hardcoded SVG (`ROM: 89°`, `Knee: 178°` literals); `ai.service.analyzeFrame()` returns zeros |
| **WebSocket client** | ❌ **Missing** | zero `new WebSocket` usages in `frontend/`; backend relay exists and is tested |
| **MobiPhysio dataset** | ❌ **Absent** | no dataset files anywhere in the repo; only named in MEMORY.md |
| **Model training** | ❌ **Not started** | `ai-engine/preprocessing/` + `training/` are empty `__init__.py`; torch not installed |
| **Deployment** | ⚠️ **Unverified** | compose/Dockerfile updated with migrate step; no Docker/PostgreSQL in this environment |

---

## What exists and works

### Backend (`backend/app/`, Python 3.14.4)
- **Auth:** JWT + httpOnly cookies, refresh rotation with reuse detection, rate limiting, password reset.
- **Authorization:** role checks in every router; doctor↔patient assignment enforcement; `_accessible_patient` on analytics.
- **Domain APIs:** conditions, exercises (incl. multipart video upload + signed URL), prescriptions (atomic exercise-list replace), sessions (start / ws-ticket / get / complete + automatic report), reports (PDF/CSV export, signoff, append-only feedback), appointments (availability, conflict 409, state machine), notifications, analytics (patient/daily/weekly/monthly), admin (system-status, users, doctor verify).
- **Real-time:** `/ws/rehab/{session_id}` with ticket or first-message auth, room broadcast, heartbeat, `PostureDetectionEvent` persistence (rate-limited), doctor-assignment authorization.
- **AI bridge:** `POST /api/v1/ai/analyze` (multipart, `MAX_FRAMES=10`) → engine → persists `AIAnalysisRecord`; `GET /api/v1/ai/health` probes the engine.
- **Infra:** Alembic migration, FK-order validator, `deployment/` migrate step + healthchecks.

### AI engine (`ai-engine/`, Python 3.13.2, isolated venv)
- MediaPipe PoseLandmarker (Tasks API), lazy load, atomic model download (`models/pose_landmarker_full.task`, 9 MB, git-ignored).
- Pure geometry features (angles become `None`, never `0`, when unreliable).
- **Declarative 10-exercise YAML catalog** whose `backend_condition_name` / `backend_exercise_title` match `backend/app/seed.py` exactly (asserted in tests).
- Three-valued posture verdicts (`CORRECT | INCORRECT | UNCERTAIN`), phase bands, hysteresis/min-travel/duration-gated repetition counting.
- `AnalysisEngine` + TTL capped session store; `GET /health`, `POST /analyze` on **:8010**, plus `/api/v1/ai/*`.
- Evaluation helpers: latency percentiles, label agreement, SHA-256 model registry.

### Frontend (`frontend/`, Next.js 15 / React 19 / TS)
- 31 pages, route-config + RouteGuard + api-client + auth.service (live), Zustand stores, camera hook, AI panel components.
- Production build verified; type-check and lint clean.

---

## Known gaps (by stage)

See [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) for the full plan. Summary:

1. **Dataset & training** — MobiPhysio is not present; no preprocessing/training code exists. *(Stage 5)*
2. **Real-time inference UI** — the skeleton overlay and telemetry are simulated, not fed by inference. *(Stage 6)*
3. **Frontend ↔ engine live path** — no WebSocket client; frame capture never reaches the engine. *(Stage 7)*
4. **Doctor live monitoring UI** — backend WS authorizes doctors, but no doctor page consumes it. *(Stage 8)*
5. **Analytics & insights** — backend endpoints exist and are tested; frontend analytics pages read mock data. *(Stage 9)*
6. **E2E / performance / deployment verification** — no end-to-end suite; no PostgreSQL or Docker available here. *(Stage 10)*

---

## Test evidence (this snapshot)

```bash
cd backend     && .venv/Scripts/python -m pytest -q   # 34 passed, 4 skipped  (engine down)
                                             # 37 passed, 1 skipped  (engine up)
cd ai-engine   && .venv/Scripts/python -m pytest -q   # 117 passed
cd backend     && .venv/Scripts/python check_migration_order.py   # exit 0
cd frontend    && npm run type-check && npm run lint && npm run build   # 0 / 0 / 0
```

The 4 skipped backend tests are `test_ai_engine_integration.py`; they run only when an engine is
listening on `:8010`. Starting `ai-engine` flips them on and flips the offline-contract test off —
the suite is green either way by design.

---

## Environment constraints (unchanged)

- **No PostgreSQL, no Docker, no psql** in this environment → real `alembic upgrade head` against PG 16 and `docker compose up` remain **unverified** and must not be claimed as done.
- **No MobiPhysio dataset** → no real model has been trained. Any metrics produced by the training pipeline on synthetic fixtures are **pipeline verification only**, never clinical results.

---

## Git

```
5ee9f75 docs(memory): record R-1/R-9/R-10/R-11 resolved after 47e60d5
47e60d5 feat: backend + frontend stages, engine integration, housekeeping
465c64b feat(ai-engine): Stage 5 pose-analysis foundation
8a13d6e chore: initial bootstrap of PHYSIO_NOVA development environment
```
Working tree clean at snapshot time.
