# PHYSIO_NOVA — Persistent Development Memory

> **Single source of truth for every PHYSIO_NOVA development session.**
> Read this file first. Inspect source code before assuming. Update incrementally after every meaningful change.
> Never mark a feature complete without verification. Never record secrets.

**Last updated:** 2026-11-11 (repository audit for master Stage 5–10 execution)

> **Companion documents (created in the 2026-11-11 audit):**
> - [`CURRENT_STATUS.md`](CURRENT_STATUS.md) — honest per-layer status + test evidence
> - [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) — the Stage 5–10 plan, with a **stage-numbering
>   collision warning**: the master prompt's Stage 5 (dataset/training) is *not* MEMORY's Stage 5
>   (AI engine foundation, already complete). Read that warning before acting on either file.

---

## SECTION 1 — PROJECT IDENTITY

**Name:** PHYSIO_NOVA
**Description:** AI-Powered Physiotherapy Rehabilitation & Real-Time Biomechanical Telemetry Platform.

An intelligent rehabilitation platform that guides patients through physiotherapy exercises,
analyzes posture and range of motion (ROM) in real time via computer vision, and delivers
objective progress metrics to therapists.

**Philosophy:** *"We are not replacing physiotherapists; we are extending their reach using AI."*

**Main objectives**
- Guide patients through prescribed home-exercise programs with real-time form feedback.
- Give clinicians objective, measurement-backed progress data instead of self-reported guesses.
- Detect posture deviation / unsafe ROM during a session and surface it immediately.
- Keep all patient data behind server-side access control and explicit consent.

**Target users & workflows**

| Role | Workflow |
|---|---|
| **Patient** | Register → assigned to a doctor → receives prescription → performs exercise sessions with camera/telemetry → session auto-generates a report → views progress & analytics → books appointments → reads doctor feedback. |
| **Doctor** | Register → **admin verifies license** → manages patients & assignments → creates conditions/exercises → prescribes → monitors live session (WebSocket) → signs off / leaves feedback on reports → views practice analytics. |
| **Admin** | Verifies doctors → manages users & content → views system status, audit-driven counters and platform analytics. |

**AI-powered physiotherapy capabilities (design intent)**
- Real-time pose estimation (MediaPipe) → joint-angle telemetry over an authenticated WebSocket.
- Per-rep counting, accuracy scoring, posture-deviation events persisted as `posture_detection_events`.
- Rule-based report insights today; ML model inference (PyTorch/scikit-learn) is a later stage.
- Frames are uploaded to `/api/v1/ai/analyze` for batch analysis → persisted `ai_analysis_records`.

**Overall architecture** — four independently deployable modules:

```
frontend/   Next.js 15 App Router (browser, cookie sessions, demo-mode mock layer)
backend/    FastAPI async REST + WebSocket  ← authoritative for ALL authz
ai-engine/  CV/ML pipeline (separate process, HTTP from backend, NOT from browser)
database/   PostgreSQL schema docs + Alembic migrations
```

---

## SECTION 2 — COMPLETE DEVELOPMENT HISTORY

> Chronology reconstructed from **git history + file mtimes + actual code**, not from prior chat summaries.

### Stage 0 — Environment Setup — **COMPLETED**
- Repo bootstrap, single commit `8a13d6e chore: initial bootstrap of PHYSIO_NOVA development environment`.
- Multi-stack `.gitignore`, root `README.md`, directory skeleton for frontend/backend/ai-engine/database/docs/deployment.
- Toolchain verified this session: **Node v24.15.0, npm 11.12.1, Python 3.14.4**.
- `backend/.venv` created with Python 3.14.4; `frontend/node_modules` installed.

### Stage 1 — Frontend Development — **COMPLETED** (2026-11-10 21:35 → 23:49)
- Landing page + public routes: `/`, `/about`, `/accessibility`, `/login`, `/register`, `/forgot-password`.
- **Doctor portal: 10 pages** — dashboard, patients, patients/[id], appointments, exercises,
  exercises/upload, prescriptions, reports, analytics, settings.
- **Patient portal: 9 pages** — dashboard, exercises, exercises/[id], appointments, conditions,
  progress, reports, ai-rehab, settings.
- **Admin portal: 6 pages** — dashboard, users, doctors, content, analytics, settings.
- Branded `app/not-found.tsx` (404) + `app/error.tsx` (error boundary).
- Components: `components/{ai,auth,doctor,patient,shared,ui}/`, Shadcn-style primitives
  (badge, card, dialog, input, progress, select, textarea, button).
- Analytics charts (Recharts), doctor verification UI, condition/exercise management UI, admin settings.
- `hooks/use-camera.ts`, `data/` mock fixtures, Zustand stores, `types/index.ts`.

### Stage 2 — Frontend Hardening — **COMPLETED** (2026-11-10 23:40 → 23:56)
- **Role-based route protection:** `lib/route-config.ts` (PUBLIC_PATHS, PROTECTED_SEGMENTS,
  `getRequiredRole`, `dashboardPathForRole`, open-redirect sanitising for `?next=`) +
  `components/auth/route-guard.tsx` mounted once per portal in `app/{doctor,patient,admin}/layout.tsx`.
  ⚠️ **Client-side UX only — there is NO `middleware.ts`.** Server/edge protection is intentionally absent;
  authorization is enforced by the backend (see Section 11, decision D8).
- **Auth architecture:** `store/use-auth-store.ts` (`loading | authenticated | unauthenticated`,
  idempotent `initialize()`, session-expired listener).
- **Centralized API client:** `services/api-client.ts` — env base URL, 15 s timeout, envelope
  unwrapping, `credentials:"include"`, structured `ApiError`, 401 → `physionova:session-expired` event.
- **TypeScript API contracts:** `types/index.ts` (normative) + `ApiResponse<T>` envelope.
- **Frontend↔backend endpoint documentation:** `docs/api/frontend-api-contract.md` (499 lines,
  39 REST + 1 WebSocket, 12 groups, authorization matrix).
- **Secure session handling:** httpOnly cookies only; no tokens in JS storage.
- **Env config:** `frontend/.env.example` (4 vars).
- **Reported verification (Stage 2):** `type-check` 0 errors, `lint` 0 errors, `build` 32 pages.
  Build artifacts present: `frontend/.next/BUILD_ID`, `tsconfig.tsbuildinfo` (2026-11-10 23:56).
  ⚠️ **Not re-verified in the recovery session** → tracked as NEEDS VERIFICATION.

### Stage 3/4 — Backend Development — **RESUMED + HARDENED 2026-11-11** (was interrupted 00:51)
> The prompt calls this "Stage 4"; prior notes called it Stage 3. The codebase shows one continuous
> backend build-out, so it is recorded here as **Stage 3/4 — Backend**.

Reconstructed sub-chronology (file mtimes, all 2026-11-11):

| Time | Action |
|---|---|
| 00:18 | `tmp_smoke_auth.py` + auth stack verified (29 checks) |
| 00:19 | `admin.py`, `notification.py` (incl. notify-on-verify) |
| 00:21 | `tmp_smoke_admin.py` verified (19 checks) |
| 00:35 | `tmp_smoke_clinical.py` verified (63 checks) |
| 00:39–00:50 | notifications, prescriptions, patients, analytics_service, sessions, ai, ws, realtime, ws_tickets |
| 00:50 | `tmp_smoke_apps.py` written+run → **4 failures observed** |
| **00:51** | **`analytics.py` written — LAST FILE. Session interrupted (daily usage limit).** |

**Delivered before interruption (verified by re-running smoke suites this session):**

| Suite | Result |
|---|---|
| `tmp_smoke_auth.py` | **29 / 29 PASS** |
| `tmp_smoke_admin.py` | **19 / 19 PASS** |
| `tmp_smoke_clinical.py` | **63 / 63 PASS** |
| `tmp_smoke_apps.py` | **50 PASS / 4 FAIL** ❌ |
| `pytest` (`tests/test_health.py`) | **1 / 1 PASS** |

**Complete:** app package, 24 models / 18 domain entities, core (config, security, dependencies,
permissions, rate-limit, exceptions), async DB layer, 12 services, **14 routers = 66 routes**,
seed script, 4 smoke suites (~161 assertions).

**Interrupted / not started at cut-off:**
1. `analytics.py` — helper `_accessible_patient` (404-then-403 ordering) defined but **never wired in**.
2. `tmp_smoke_apps.py` — 3 notification assertions stale/failing.
3. `requirements.txt` missing 3 imported packages.
4. `ws.py:124` `user.is_active` → `AttributeError` (attribute does not exist).
5. **No Alembic migrations at all** — no production table-creation path.
6. Smoke suites not converted to pytest (only `test_health.py` runs under pytest).
7. `backend/.env.example` stale vs `config.py`.

#### Resumed 2026-11-11 (this session) — all 7 items closed, Tasks A–F complete

| # | Was | Now |
|---|---|---|
| 1 | `_accessible_patient` never wired | ✅ wired into all 4 analytics endpoints |
| 2 | 3 stale notification assertions | ✅ made type-aware during the pytest port |
| 3 | 3 missing packages | ✅ `reportlab`/`python-multipart`/`aiosqlite`/`greenlet` added; `pip install` = 0 |
| 4 | `ws.py` `user.is_active` | ✅ `user.status != "active"` |
| 5 | no migrations | ✅ initial migration, SQLite round-trip + offline PG SQL verified (**real PG still outstanding**) |
| 6 | smoke suites not under pytest | ✅ **34 tests / ~241 assertions, 0 failures**; `tmp_smoke_*` deleted |
| 7 | stale `.env.example` | ✅ 47 keys regenerated from `config.py` |

Also discovered and fixed while verifying: **R-20** (`PasswordHash.from_argon2id()` never existed
→ every login would have crashed), **R-21** (Alembic `render_item` hook silently dropped columns),
**R-22** (`conditions ⇄ exercises` FK cycle). Deployment files gained a migrate step + postgres
healthcheck. Full evidence: **Section 10 → Task F gate**.

### Stage 5 — AI engine foundation — **COMPLETED + VERIFIED (2026-11-11)**
`ai-engine/` went from empty skeleton to a runnable service: MediaPipe pose wrapper, feature
extraction, declarative 10-exercise YAML catalog (mirrors `seed.py` exactly), three-valued posture
analysis, repetition counting, FastAPI (`/health` + `/analyze` on :8010 exactly as
`backend/app/api/v1/ai.py` calls them, plus `/api/v1/ai/*`), evaluation/metrics, **117 pytest
passing**, and a live 29-point contract check against a booted uvicorn. See
`ai-engine/CURRENT_STATUS.md` and `ai-engine/README.md`.

### Stage 5+ — REMAINING
MobiPhysio integration, deployment hardening, frontend service wiring (31 of 39 documented
endpoints have no service implementation), AI model training (deliberately deferred).

---

## SECTION 3 — CURRENT TECHNOLOGY STACK (verified)

**Frontend** — `frontend/package.json`
- Next.js **15.5.x** (`^15.1.7`), React **19**, React DOM 19, TypeScript **5.7.3**
- Tailwind CSS **3.4** + `tailwindcss-animate`, Autoprefixer, PostCSS
- Shadcn UI conventions (`components.json`) built on Radix (`@radix-ui/react-slot`)
- Framer Motion, Lucide React, Zustand, TanStack Query (`@tanstack/react-query`),
  Recharts, React Hook Form + Zod, React Webcam, `clsx`/`tailwind-merge`/`class-variance-authority`
- ESLint 9 + `eslint-config-next`
- Scripts: `dev`, `build`, `start`, `lint`, **`type-check` = `tsc --noEmit`**

**Backend** — `backend/.venv` (Python **3.14.4**), `backend/requirements.txt`
- FastAPI **0.162.3**, Uvicorn **0.54.0**, Starlette **1.10.0**
- SQLAlchemy **2.1.8** (async), Alembic **1.20.1**, asyncpg **0.32.0**, psycopg2-binary **2.9.13**
- Pydantic **2.14.3**, pydantic-settings **2.16.2**, python-dotenv **1.2.4**
- PyJWT **2.15.1** (HS256), pwdlib **0.3.1** + bcrypt **5.0.0**, argon2-cffi **25.1.0**
- pytest **8.4.2**, pytest-asyncio **0.26.0**, httpx **0.28.1**
- Installed ad-hoc (NOT yet in requirements.txt): **reportlab 5.1.0, python-multipart 0.0.33, aiosqlite 0.22.1**

**Database** — PostgreSQL 16 (target; `deployment/docker-compose.yml` uses `postgres:16-alpine`).
⚠️ **No PostgreSQL server reachable in this environment** (no `psql`, no `docker`, port 5432 closed).

**AI engine** — `ai-engine/` **IMPLEMENTED + VERIFIED 2026-11-11.** Isolated `.venv`, Python **3.13.2**
(no 3.11 on this host; 3.14 avoided because mediapipe wheels lag).
- FastAPI **0.162.4**, Pydantic **2.14.3**, pydantic-settings, python-multipart
- **mediapipe 1.2.2** (Tasks API: `tasks.python.vision.PoseLandmarker` — the legacy
  `mediapipe.python.solutions` **does not exist** in 1.x, so the 33-landmark names are declared in
  `schemas/landmarks.py`), opencv-python **5.0.0**, numpy **2.5.4**
- **PyYAML 6.0.3** (catalog; imported directly, not just transitive), scikit-learn **1.9.1**,
  pandas 3.1.1 (present but unused — removed from requirements on purpose), pillow
- pytest **9.2.0**, httpx 0.28.1 — `pytest -q` → **117 passed**
- **torch NOT installed** (~2.5 GB, no trained model — `requirements-ml.txt` deferred)
- Pose bundle `models/pose_landmarker_full.task` (9.0 MB, official Google, **git-ignored**,
  auto-downloaded on first use; variants lite 5.5 / full 9 / heavy 29 MB)

**Not used anywhere:** Redis, Celery, S3 SDK, Docker (in this env), SMTP.

---

## SECTION 4 — DIRECTORY STRUCTURE (actual)

```
PHYSIO_NOVA/
├── MEMORY.md                     ← this file (persistent handover doc)
├── README.md                     architecture, env vars, commands, status
├── .gitignore                    multi-stack
├── .pytest_cache/                ← root-level pytest cache (from a root-level run)
│
├── frontend/                     Next.js 15 — Stage 1+2 COMPLETE
│   ├── app/                      31 page.tsx: 6 public, 10 doctor, 9 patient, 6 admin
│   │   ├── layout.tsx, page.tsx, providers.tsx, error.tsx, not-found.tsx
│   │   ├── doctor/|patient/|admin/  each with layout.tsx → <RouteGuard role=…>
│   │   └── login|register|forgot-password|about|accessibility/
│   ├── components/               ai/ auth/ doctor/ patient/ shared/ ui/
│   ├── lib/route-config.ts       role map + open-redirect guard (client UX only)
│   ├── services/                 api-client.ts + 11 *.service.ts (only auth is live)
│   ├── store/                    use-auth-store, use-rehab-store, use-accessibility-store, use-app-store
│   ├── types/index.ts            NORMATIVE API/domain schema reference
│   ├── hooks/use-camera.ts, data/, styles/, public/
│   └── .env.example              4 vars
│
├── backend/                      FastAPI — Stage 3/4 (see Section 2)
│   ├── app/                      ★ THE REAL APPLICATION (tracked since `47e60d5`)
│   │   ├── main.py               entrypoint: CORS, CSRF origin check, handlers, /health, routers
│   │   ├── api/v1/               14 routers + router.py aggregator + ws.py (root-mounted)
│   │   ├── core/                 config, security, dependencies, permissions, rate_limit, exceptions
│   │   ├── database/             base.py (Base/GUID/mixins), connection.py (lazy async engine)
│   │   ├── models/               user.py, clinical.py, activity.py → 24 classes
│   │   ├── schemas/              common.py (envelope), auth.py, user.py, domain.py (payload builders)
│   │   ├── services/             12 modules (auth, analytics, reports, report_pdf, storage, …)
│   │   └── seed.py               idempotent: admin user + 10 conditions/exercises
│   ├── tests/                    ★ live pytest suite (only test_health.py today)
│   ├── requirements.txt, .env.example
│   ├── .venv/                    Python 3.14.4
│   ├── storage/                   local upload root — gitignored, `mkdir` on demand (R-10)
│   └── tmp_smoke_{auth,admin,apps,clinical}.py + tmp_smoke*.db   DELETED 2026-11-11
│
│   ~~backend/{api,core,database,models,schemas,services}/~~   DELETED 2026-11-11 (R-11)
│                                  were: empty `__init__.py` docstrings + stale `core/config.py`
│                                  (pydantic-v1 style, ACCESS_TOKEN_EXPIRE_MINUTES=60).
│                                  Nothing in app/ imported them; recoverable from git.
│
├── ai-engine/                    ★ Stage 5 COMPLETE (2026-11-11) — see CURRENT_STATUS.md
│   ├── core/                      config.py (PORT=8010, MODEL_VERSION, thresholds), logging
│   ├── pose/landmarker.py         MediaPipe PoseLandmarker, lazy load, atomic download
│   ├── features/angles.py         pure geometry + FeatureExtractor (None when unreliable)
│   ├── exercises/schema.py        declarative ExerciseDefinition (Pydantic, validates wiring)
│   ├── exercises/registry.py      YAML load + id_map.json + resolve_by_backend_ids()
│   ├── exercises/catalog/*.yaml   ★ 10 files, one per seed.py condition/exercise pair
│   ├── exercises/id_map.json      EMPTY by design — backend UUIDs are per-database
│   ├── schemas/                   landmarks.py (33-point topology), responses.py (contract §12)
│   ├── analysis/                  recognition.py, posture.py (3-valued rules), repetition.py
│   ├── inference/engine.py        AnalysisEngine orchestration; state.py = TTL session store
│   ├── api/app.py                 FastAPI factory; api/routes.py = /analyze + /api/v1/ai/*
│   ├── evaluation/metrics.py      latency p50/p95, label agreement, SHA-256 model registry
│   ├── tests/                     ★ 117 tests (pytest.ini: testpaths=tests, pythonpath=.)
│   ├── README.md, CURRENT_STATUS.md, requirements.txt, .env.example, .gitignore
│   └── .venv/                     Python 3.13.2 (isolated from backend)
├── database/
│   ├── documentation/schema_design.md   ⚠️ OUTDATED (describes therapy_programs/therapist
│   │                                     roles that do not match app/models — superseded by §5)
│   └── migrations/README.md             placeholder only — no real migrations here
├── docs/
│   ├── api/frontend-api-contract.md     ★ NORMATIVE contract, 40 endpoints (39 REST + 1 WS)
│   ├── api/endpoints.md                 short legacy summary
│   ├── architecture/overview.md
│   └── development/setup_guide.md
└── deployment/
    ├── Dockerfile.backend, Dockerfile.frontend
    └── docker-compose.yml         postgres + backend + frontend (no migrate step yet)
```

---

## SECTION 5 — DATABASE ARCHITECTURE

**Technology:** PostgreSQL 16 via `postgresql+asyncpg://` (async SQLAlchemy 2.1).
Connection is **lazy** — `app/database/connection.py` creates the engine on first use, so the
app boots without a database. `DATABASE_URL` comes from `Settings` (env / `.env`), default
`postgresql+asyncpg://postgres:password@localhost:5432/physio_nova_dev`.

**Table creation today:** schema is owned by **Alembic** — `alembic upgrade head` applies
`migrations/versions/5d9f8efcefca_initial_schema.py` (Task A). There is still **no** `create_all`
in `main.py`, and the Dockerfile/compose run the migrate step **only** — verified against SQLite
and offline `--sql`, **never against a real PostgreSQL** (no server here).

**Base & mixins** (`app/database/base.py`): `DeclarativeBase` with a deterministic constraint
naming convention (Alembic-ready), `GUID` TypeDecorator (native UUID on PG / `CHAR(36)` elsewhere),
`UUIDPkMixin`, `TimestampMixin`, `SoftDeleteMixin`, `utcnow`/`ensure_utc`.

### Implemented entities — 23 model classes / 23 tables (18 domain + 5 supporting), ALL COMPLETE
> Row 24 below is the base/mixins, not a table. Counts verified 2026-11-11 by iterating
> `Base.metadata.tables` and `Base.registry._class_registry`.

| # | Model | Table | Key relations |
|---|---|---|---|
| 1 | `User` | `users` | PK uuid; email unique; `role` patient/doctor/admin; `status` active/suspended; soft-delete; → doctor_profile, patient_profile, admin_profile |
| 2 | `DoctorProfile` | `doctor_profiles` | `user_id` UNIQUE → users; qualification, registration_number UNIQUE, verification_status/notes, verified_at, verified_by_id |
| 3 | `PatientProfile` | `patient_profiles` | `user_id` UNIQUE → users; age, gender, emergency_contact (text), medical_history_notes, treatment_start_date |
| 4 | `AdminProfile` | `admin_profiles` | `user_id` UNIQUE → users; title — **model only, no API** |
| 5 | `EmergencyContact` | `emergency_contacts` | `patient_id` → patient_profiles; name, relationship, phone, is_primary — **model only, no API** |
| 6 | `RefreshToken` | `refresh_tokens` | `user_id` → users; jti UNIQUE, family_id (rotation reuse detection), expires_at, revoked_at |
| 7 | `PasswordResetToken` | `password_reset_tokens` | `user_id` → users; token_hash UNIQUE, expires_at, used_at |
| 8 | `Condition` | `conditions` | name UNIQUE, body_region, `recommended_exercise_id` → exercises; JSON lists (instructions, precautions, contraindications, goals); soft-delete |
| 9 | `Exercise` | `exercises` | `condition_id` → conditions; target_reps/sets/duration, difficulty, JSON arrays (posture_guidelines, common_mistakes, correction_prompts), `created_by_id` → users; soft-delete |
| 10 | `ExerciseVideo` | `exercise_videos` | `exercise_id` → exercises; storage_key, mime_type, size_bytes, is_primary, uploaded_by_id |
| 11 | `DoctorPatientAssignment` | `doctor_patient_assignments` | `doctor_id`+`patient_id`+`condition_id`; `is_active`; 2 composite indexes |
| 12 | `Prescription` | `prescriptions` | `patient_id`, `doctor_id`, `condition_id`; status Active/Completed/Paused; soft-delete |
| 13 | `PrescriptionExercise` | `prescription_exercises` | `prescription_id`, `exercise_id`; target_reps/sets, order_index |
| 14 | `ExerciseSession` | `exercise_sessions` | `patient_id`, `exercise_id`, `prescription_id`; status in_progress/paused/completed/interrupted; reps, accuracy, ROM, `feedback_events` JSON |
| 15 | `SessionExercise` | `session_exercises` | `session_id`, `exercise_id`, `prescription_exercise_id` |
| 16 | `PostureDetectionEvent` | `posture_detection_events` | `session_id`, `exercise_id`; event_type, severity, joint, rep_index, details JSON (**no raw video stored**) |
| 17 | `ProgressReport` | `progress_reports` | `session_id` UNIQUE; version, correct/incorrect reps, posture_accuracy, summary JSON, `ai_insights[]`, therapist_sign_off |
| 18 | `DoctorFeedback` | `doctor_feedback` | `report_id`, `doctor_id`; append-only notes |
| 19 | `DoctorReview` | `doctor_reviews` | **model only, no API** |
| 20 | `Appointment` | `appointments` | `patient_id`, `doctor_id`, date_time, type, status Scheduled/In Progress/Completed/Cancelled, meeting_url |
| 21 | `Notification` | `notifications` | `user_id`, type, title, body, `data` JSON, is_read |
| 22 | `AuditLog` | `audit_logs` | actor_id, action, resource_type/id, ip, user_agent, details JSON — **write-only, no read endpoint** |
| 23 | `AIAnalysisRecord` | `ai_analysis_records` | `session_id`, `patient_id`, model_version, input_meta JSON, output JSON, duration_ms |
| 24 | *(mixins/base)* | — | `Base`, `GUID`, `UUIDPkMixin`, `TimestampMixin`, `SoftDeleteMixin` |

**Migrations:** ✅ **PRESENT** (Task A, 2026-11-11) — `backend/alembic.ini`,
`backend/migrations/` + `versions/5d9f8efcefca_initial_schema.py`, FK create-order validator
`backend/check_migration_order.py`, migrate step in `deployment/`. `database/migrations/README.md`
documents Alembic's own workflow. **Outstanding: the real PostgreSQL run.**

**Missing relative to expectations:** none of the 18 required domain entities are missing.
Functional gaps are API-level only: EmergencyContact CRUD, DoctorReview API, AuditLog read API,
patient profile **update**, admin suspend/activate user.

---

## SECTION 6 — API DOCUMENTATION

**Normative source:** `docs/api/frontend-api-contract.md` (499 lines — 39 REST + 1 WebSocket).
**Implementation source:** `backend/app/api/v1/*.py` (66 routes incl. 2 health + 1 WS).

**Conventions (both sides):** base `/api/v1`; success envelope
`{ success, data, message?, timestamp }` built by `schemas/common.ok()/resource()`; errors are
`{ detail, code? }` (422 uses FastAPI's `{"detail":[…]}`); **httpOnly cookie auth**
(`pn_access` 15 min / `pn_refresh` 14 d, refresh path-scoped to `/api/v1/auth`), Bearer also accepted;
pagination `{ items, page, page_size, total, total_pages }`.

### Implemented endpoints (66 routes) — status: ALL IMPLEMENTED, no stubs

| Group | File | Endpoints | Roles |
|---|---|---|---|
| Health | `main.py` `router.py` | `GET /health`, `GET /api/v1/health` (DB reachability) | public |
| Auth | `auth.py` (8) | POST register/patient · register/doctor · login · logout · refresh · forgot-password · reset-password; GET me | public / authenticated; rate-limited |
| Admin | `admin.py` (4) | GET system-status · users · doctors/pending; POST doctors/{id}/verify | **admin** |
| Doctors | `doctors.py` (6) | GET me · patients · patients/{id} · dashboard · patients/{id}/prescriptions; POST patients/{id}/assignments | verified doctor |
| Patients | `patients.py` (7) | GET me · conditions · exercises · prescriptions · dashboard · {id}/sessions · {id}/profile | patient (last two: self/assigned doctor/admin) |
| Conditions | `conditions.py` (5) | GET list · {id}; POST · PUT · DELETE | authenticated; write = admin or verified doctor; delete = admin |
| Exercises | `exercises.py` (6) | GET list · {id}; POST · PUT · DELETE; POST {id}/videos (multipart) | authenticated; write = admin or verified doctor |
| Prescriptions | `prescriptions.py` (5) | POST; GET list · {id}; PUT · {id}; DELETE {id} | owner / prescribing / assigned doctor / admin |
| Sessions | `sessions.py` (4) | POST; POST {id}/ws-ticket; GET {id}; POST {id}/complete | patient owns session |
| Reports | `reports.py` (5) | GET list · {id}; GET {id}/export?format=pdf\|csv; POST {id}/signoff · {id}/feedback | involved parties; signoff/feedback = assigned doctor or admin |
| Files | `files.py` (1) | GET /files/{token} — HMAC signed, expiring (**token is the grant**) | public by design |
| Analytics | `analytics.py` (4) | GET patients/{id} · /daily · /weekly · /monthly | self / assigned doctor / admin |
| Appointments | `appointments.py` (4) | GET availability · list; POST; PATCH {id} | participant or admin; admin cannot POST |
| Notifications | `notifications.py` (2) | GET list (`?unread=`); PATCH {id}/read | owner only |
| AI | `ai.py` (2) | GET /ai/health; POST /ai/analyze (multipart, ≤10 frames) | patient or doctor; 503 when engine offline |
| WebSocket | `ws.py` (root) | `ws://…/ws/rehab/{session_id}` — one-time ticket \| JWT \| first-msg auth; close codes 4401/4403/4404; persists posture events | session participants |

### Frontend wiring status

| | Count |
|---|---|
| Documented in contract | 40 (39 REST + 1 WS) |
| **Wired to real HTTP in a `*.service.ts`** | **8** — all in `auth.service.ts` (login, register patient/doctor, logout, me, refresh, forgot/reset password) |
| **Not wired (still MOCK** or missing**)** | **31** — doctors, patients, exercises, sessions, reports, analytics, appointments, notifications, AI |
| Other issues | `ai.service.ts` hardcodes `http://localhost:8000/health` (bypasses `API_BASE_URL`, violates contract §14.1); `NEXT_PUBLIC_DEMO_MODE` defaults **ON** so even auth makes no network call |

### Known implementation gaps / bugs (backend)

| ID | Issue | Severity |
|---|---|---|
| B-1 | `analytics.py` — `_accessible_patient` (404-then-403) defined but never called; unknown patient returns **403 instead of 404** (contract §9 requires 404) | **High — unfixed, from interruption** |
| B-2 | `ws.py:124` — `user.is_active` does not exist on `User` (has `status`) → `AttributeError`, socket dies without 4401 | **High — unfixed** |
| B-3 | `requirements.txt` missing `reportlab`, `python-multipart`, `aiosqlite` (all imported) → clean install cannot boot the app / PDF export 500 | **High — unfixed** |
| B-4 | No Alembic migrations → no production table creation | **High — unfixed** |
| B-5 | `exercises.py` DELETE lacks the `is_verified` re-check that PUT has | Low |
| B-6 | `analytics.py:27` `_accessible_patient` unused (same as B-1) | — |
| B-7 | `email.py` console backend only; `EMAIL_BACKEND=smtp` + `SMTP_*` settings exist but nothing reads them | Medium (dev OK) |
| B-8 | S3 storage branch is config-only; `STORAGE_BACKEND=s3` would not work | Low |
| B-9 | `doctors.py` `_accessible_patient`-equivalent ordering differs across routers (some 404→403, some 403) | Low |
| B-10 | Dead code: `permissions.require_roles`, `ensure_is_patient`, `schemas TokenPair/PageOf/HealthData/UUIDPath/PaginationMeta`, `analytics._accessible_patient` (pre-fix) | Cleanup |

---

## SECTION 7 — DEVELOPMENT STATUS TRACKER

| # | Area | Status | Evidence / notes |
|---|---|---|---|
| 1 | Environment setup | **COMPLETED** | Node 24.15.0, npm 11.12.1, Python 3.14.4, `.venv` + `node_modules` installed |
| 2 | Frontend | **COMPLETED** (RE-VERIFIED 2026-11-11) | `type-check` exit 0 · `lint` exit 0 (5 **warnings**, all `no-unused-vars`, no errors) · `build` exit 0 (full route table prerendered). Still 31 of 39 endpoints unwired (Task H) |
| 3 | Frontend auth hardening | **COMPLETED** | route-config + RouteGuard + api-client + auth.service + contract doc; ⚠️ client-side only, no middleware.ts (by design) |
| 4 | Backend configuration | **COMPLETED** | `app/core/config.py` (pydantic-settings), CORS, CSRF origin check, exception handlers |
| 5 | Database (models) | **COMPLETED** | 23 model classes / **23 tables** = 18 domain + 5 supporting, all relationships present (counts verified against `Base.metadata` 2026-11-11) |
| 6 | Database (migrations) | **COMPLETED** (2026-11-11) | `alembic.ini` + `migrations/` + `versions/5d9f8efcefca_initial_schema.py`; SQLite round-trip + offline PG SQL verified; **real PostgreSQL run still outstanding** |
| 7 | Authentication | **COMPLETED** | JWT + httpOnly cookies, refresh rotation w/ reuse detection, rate limiting — `tests/test_auth.py` 8/8 |
| 8 | Authorization | **COMPLETED** | `permissions.py` (verified-doctor, assignment, patient access), role checks in every router |
| 9 | Doctor management | **COMPLETED** | `doctors.py` 6 endpoints + admin verify flow — `tests/test_admin.py` 7/7 |
| 10 | Patient management | **COMPLETED** | `patients.py` 7 endpoints |
| 11 | Condition management | **COMPLETED** | `conditions.py` 5 endpoints + seed of 10 conditions |
| 12 | Exercise management | **COMPLETED** | `exercises.py` 6 incl. multipart video upload + signed URL |
| 13 | Prescription management | **COMPLETED** | `prescriptions.py` 5 endpoints, atomic exercise-list replace |
| 14 | Session management | **COMPLETED** | `sessions.py` 4 endpoints + report generation on complete — `tests/test_clinical.py` 9/9 |
| 15 | Reports | **COMPLETED** | `reports.py` 5 incl. PDF/CSV export, signoff, append-only feedback |
| 16 | Analytics | **COMPLETED** | **B-1 fixed** — all 4 endpoints call `_accessible_patient` (404 then 403, per contract §9); covered in `tests/test_appointments_notifications_analytics.py` |
| 17 | Appointments | **COMPLETED** | availability, conflict 409, state machine |
| 18 | Notifications | **COMPLETED** | **R-4 fixed** — assertions are type-aware (`doctor_verification_status` also emitted on admin verify) |
| 19 | WebSockets | **COMPLETED** | **B-2 fixed** — `ws.py:124` now `user.status != "active"` (`is_active` never existed on `User`) |
| 20 | AI engine | **COMPLETED** (foundation, 2026-11-11) | `ai-engine/` fully implemented: pose → features → 3-valued posture verdict → rep counting → FastAPI on **:8010**; `pytest -q` → **117 passed**; **end-to-end now proven both ways** — `backend/tests/test_ai_engine_integration.py` runs the real multipart round trip (engine up: 37 passed/1 skipped; engine down: 34 passed/4 skipped). Committed as `465c64b` |
| 21 | MobiPhysio integration | **PENDING** | not present anywhere in the repo |
| 22 | Real-time posture detection | **PARTIAL** | WS + `PostureDetectionEvent` persistence done; engine now exists but the WS relay does not call it yet (it can use `POST /api/v1/ai/analyze-landmarks`) |
| 23 | Doctor live monitoring | **PENDING** (foundation present) | WS rooms + ticket auth done; frontend not wired |
| 24 | AI-powered analysis | **PARTIAL** | rule-based report insights only; engine returns real `jointAngles`/`overallAccuracy` but no trained model — recognition is identity-based |
| 25 | Testing | **COMPLETED** (2026-11-11) | `pytest -q` → **38 tests** across `tests/{test_auth,test_admin,test_appointments_notifications_analytics,test_clinical,test_health,test_ai_engine_integration}.py`. **Both modes verified**: engine down → `34 passed, 4 skipped`; engine up → `37 passed, 1 skipped` (the offline-contract test skips when live, and vice versa). ai-engine adds its own **117** |
| 26 | Deployment | **PARTIAL** | migrate step + postgres healthcheck + env URL fixes added to `deployment/`; **never executed here (no docker)** |
| 27 | Backend deps hygiene | **COMPLETED** | **B-3 fixed** — `reportlab`, `python-multipart`, `aiosqlite`, `greenlet` added; `pip install -r requirements.txt` exits 0 |
| 28 | `.env.example` accuracy | **COMPLETED** (2026-11-11) | regenerated from `config.py` — 47 keys, parses cleanly via `Settings(_env_file=…)`; `ACCESS_TOKEN_EXPIRE_MINUTES` corrected 60 → 15 |
| 29 | Git hygiene | **COMPLETED** (2026-11-11) | **R-1 closed.** `465c64b` = ai-engine Stage 5 (56 files); `47e60d5` = everything else (186 files, +26268/-221) — full backend `app/`, frontend pages, docs, `MEMORY.md`. Working tree clean; only `.env`/`.task`/`.venv`/`storage/` stay ignored by design |
| 30 | Dead-code cleanup | **COMPLETED** (2026-11-11) | ✅ 4× `tmp_smoke*.py` + 4× `tmp_smoke*.db` deleted; ✅ **R-11** legacy `backend/{api,core,database,models,schemas,services}` deleted (7 files, zero imports, git-recoverable); ✅ **R-10** 4× junk `demo.mp4` deleted and `backend/storage/` gitignored |

---

## SECTION 8 — CONFIGURATION AND DEPENDENCIES

**Toolchain:** Node.js **v24.15.0** · npm **11.12.1** · Python **3.14.4** · Git (repo initialized).

**Backend deps** — `backend/requirements.txt` (pinned ranges): fastapi, uvicorn[standard],
sqlalchemy, **greenlet**, alembic, asyncpg, psycopg2-binary · pydantic, pydantic-settings,
python-dotenv · pyjwt[crypto], **pwdlib[argon2]** · **python-multipart**, **reportlab** ·
pytest, pytest-asyncio, httpx, **aiosqlite**.
`pip install -r requirements.txt` exits **0** on a clean run (verified 2026-11-11).

> **[RESOLVED] B-3** — `reportlab` / `python-multipart` / `aiosqlite` / `greenlet` were imported by
> app code but undeclared; `passlib`/`bcrypt` were declared but unused (and would break on
> Python ≥3.13). All corrected in `requirements.txt`. Password hashing goes through
> `PasswordHash.recommended()` → **Argon2Hasher** (`app/core/security.py`).

**Frontend deps** — see Section 3; 16 dependencies + 9 devDependencies, all installed.

**Database requirements:** PostgreSQL 16+ with asyncpg; `asyncpg` and `psycopg2-binary` installed.
⚠️ No server reachable in this environment (see Section 3).

**Environment variables** — *names only; never store real values here.*

| Scope | Variable | `.env.example` present? | Notes |
|---|---|---|---|
| backend | `PROJECT_NAME`, `VERSION`, `API_V1_STR`, `ENVIRONMENT` | ✅ | |
| backend | `HOST`, `PORT` | ✅ | |
| backend | `DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_ECHO` | ✅ | default `postgresql+asyncpg://…/physio_nova_dev` |
| backend | `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | ✅ | example value is a placeholder, not a secret; example now says **15** (matches code) |
| backend | `REFRESH_TOKEN_EXPIRE_DAYS`, `PASSWORD_MIN_LENGTH` | ✅ | |
| backend | `ACCESS_COOKIE_NAME`, `REFRESH_COOKIE_NAME`, `REFRESH_COOKIE_PATH`, `COOKIE_SECURE`, `COOKIE_SAMESITE` | ✅ | `COOKIE_SECURE` shipped commented-out (derived from `ENVIRONMENT`) |
| backend | `FRONTEND_URL`, `CORS_ORIGINS` | ✅ | |
| backend | `RATE_LIMIT_LOGIN_ATTEMPTS/_WINDOW`, `RATE_LIMIT_RESET_ATTEMPTS/_WINDOW` | ✅ | |
| backend | `PASSWORD_RESET_EXPIRE_MINUTES` | ✅ | |
| backend | `STORAGE_BACKEND`, `STORAGE_LOCAL_ROOT`, video/image caps, `S3_*`, `SIGNED_URL_EXPIRE_SECONDS` | ✅ | blank optionals (`S3_*`, `SMTP_*`) intentionally left empty |
| backend | `EMAIL_BACKEND`, `SMTP_*` | ✅ | console backend only today |
| backend | `AI_ENGINE_URL`, `AI_MODEL_VERSION` | ✅ | default `http://localhost:8010` |
| backend | `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` | ✅ | defaults exist in code — **rotate before any real deployment** |
| backend | `WS_HEARTBEAT_SECONDS` | ✅ | |
| frontend | `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_WS_URL`, `NEXT_PUBLIC_APP_NAME`, `NEXT_PUBLIC_DEMO_MODE` | ✅ | DEMO_MODE defaults **true** |
| ai-engine | `HOST`, `PORT` (8010), `MODEL_VERSION`, `ENVIRONMENT`, `LOG_LEVEL` | ✅ | rewritten 2026-11-11 to match `core/config.py` |
| ai-engine | `MODEL_PATH`, `POSE_MODEL_PATH`, `POSE_MODEL_VARIANT`, `POSE_AUTO_DOWNLOAD` | ✅ | variant lite/full/heavy selects the official Google `.task` bundle |
| ai-engine | `CONFIDENCE_THRESHOLD`, `POSE_DETECTION/PRESENCE/TRACKING_CONFIDENCE`, `INFERENCE_DEVICE`, `ENABLE_GPU_ACCELERATION` | ✅ | |
| ai-engine | `CATALOG_DIR`, `ID_MAP_PATH`, `SMOOTHING_ALPHA`, `HYSTERESIS_DEG`, `MIN_OVERALL_CONFIDENCE` | ✅ | |
| ai-engine | `SESSION_STATE_TTL_SECONDS`, `SESSION_STATE_MAX_ENTRIES`, `MAX_FRAME_BYTES`, `MAX_FRAMES_PER_REQUEST`, `CORS_ORIGINS` | ✅ | |

> Verified 2026-11-11: `Settings(_env_file=backend/.env.example)` constructs cleanly — 47 keys,
> zero unknown keys, zero missing required fields.

**Development commands**
```bash
# Frontend
cd frontend && npm install && npm run dev
npm run type-check && npm run lint && npm run build

# Backend
cd backend
.venv\Scripts\Activate.ps1            # Windows
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
python -m app.seed                    # idempotent admin + 10 conditions

# Tests (the only test entry point; no tmp_smoke_* scripts remain)
pytest -v

# Migrations
alembic upgrade head                  # TABLE (SQLite-verified; PG run still outstanding)
alembic revision --autogenerate -m "msg"
python check_migration_order.py       # FK create-order validator, exits 0

# AI engine (isolated venv — run from ai-engine/, package imports are top-level)
cd ai-engine
.venv\Scripts\Activate.ps1            # Python 3.13.2
pip install -r requirements.txt
pytest -q                              # 117 tests, ~6 s
python -m uvicorn api.app:app --host 127.0.0.1 --port 8010
# must match backend AI_ENGINE_URL (default http://localhost:8010)

# Full stack (requires Docker)
docker compose -f deployment/docker-compose.yml up --build
```

---

## SECTION 9 — ERRORS AND RESOLUTIONS

> Resolved issues stay in history permanently, marked **[RESOLVED]**.

| ID | Error / issue | Status | Resolution |
|---|---|---|---|
| R-1 | **Entire `backend/app/` package, all frontend pages, and services are UNTRACKED in git** (repo has one bootstrap commit). Total work at risk. | **[RESOLVED]** 2026-11-11 | Committed on request: `465c64b` (ai-engine) then `47e60d5` (186 files — backend, frontend, docs, MEMORY). Working tree clean; secrets/binaries excluded by `.gitignore` |
| R-2 | `ws.py:124` `user.is_active` → `AttributeError` (User has `status`, not `is_active`) | **[RESOLVED]** 2026-11-11 | Changed to `user.status != "active"` |
| R-3 | `analytics.py` unknown patient returns 403, contract requires 404 | **[RESOLVED]** 2026-11-11 | `_accessible_patient` (404-then-403) wired into all 4 endpoints; covered by `test_appointments…` analytics tests |
| R-4 | `tmp_smoke_apps.py` — 4 failures: `doctor notifications 1`, `unread filter`, `unread now 0`, `unknown patient 404` | **[RESOLVED]** 2026-11-11 | First 3: assertions now type-aware (`doctor_verification_status` also emitted on admin verify); 4th = R-3. Script deleted after porting to `tests/test_appointments_notifications_analytics.py` (9/9) |
| R-5 | `requirements.txt` missing `reportlab` / `python-multipart` / `aiosqlite` → clean install cannot boot app | **[RESOLVED]** 2026-11-11 | Added `reportlab`, `python-multipart`, `aiosqlite`, `greenlet`; dropped unused `passlib`/`bcrypt`; `pip install -r requirements.txt` exits 0 |
| R-6 | No Alembic migrations; no production table-creation path; Dockerfile/compose have no migrate step | **[RESOLVED] (except real PG run)** 2026-11-11 | `alembic.ini` + `migrations/` + `versions/5d9f8efcefca_initial_schema.py` (23 tables, conditions⇄exercises cycle handled via deferred FK); `check_migration_order.py` exits 0; SQLite upgrade/downgrade/round-trip + offline PG `--sql` verified; Dockerfile now runs `alembic upgrade head`, compose has postgres healthcheck + `depends_on: service_healthy`. **PostgreSQL itself was never reachable here — still must be run once against a real PG.** |
| R-7 | Only 1 pytest test; 161 assertions stranded in `tmp_smoke_*.py` | **[RESOLVED]** 2026-11-11 | `pytest -v` → **34 passed, 0 failed** (~241 assertions). `tests/conftest.py` forces a throwaway SQLite DB, module-scoped seed + clients, per-test rate-limit reset; loop scope set to `module` in `pytest.ini` because the async engine is loop-bound. `tmp_smoke_*.py`/`*.db` deleted |
| R-8 | `backend/.env.example` stale vs `config.py` (ACCESS_TOKEN_EXPIRE_MINUTES=60 vs code 15; missing 20+ vars) | **[RESOLVED]** 2026-11-11 | Regenerated: 47 keys covering every `Settings` field; `ACCESS_TOKEN_EXPIRE_MINUTES` corrected to 15; verified by constructing `Settings(_env_file=…)` |
| R-9 | `database/documentation/schema_design.md` describes `therapy_programs` / `role=therapist` — does **not** match `app/models` | **[RESOLVED]** 2026-11-11 | Rewritten from `Base.metadata` itself: all 23 tables with real columns, the `conditions ⇄ exercises` FK cycle, the soft-delete set, Alembic commands, and the still-outstanding real-PG caveat. It now declares itself a summary and defers to `app/models` + the migration + Section 5 |
| R-10 | 4× `tmp_smoke*.db` SQLite files + `backend/storage/**/demo.mp4` junk in working tree | **[RESOLVED]** 2026-11-11 | `tmp_smoke*.py`/`*.db` deleted earlier; now the 4× 96-byte `demo.mp4` are gone too and `backend/storage/` is **gitignored** (runtime uploads are never committed). `app/services/storage.py:98` does `folder.mkdir(parents=True, exist_ok=True)`, so the root is recreated on first upload |
| R-11 | Dead legacy dirs `backend/{api,core,database,models,schemas,services}` incl. stale duplicate `core/config.py` | **[RESOLVED]** 2026-11-11 | 7 files / ~1 KB deleted after confirming **zero** imports of those top-level names and no doc/config references. All were git-tracked → recoverable. `backend/tests/` is the live suite and was **not** touched; backend suite stayed green (`34 passed, 4 skipped`) |
| R-12 | pytest emits `asyncio.get_event_loop_policy` DeprecationWarnings (Python 3.14 → removed in 3.16) | **RESOLVED (accepted)** | Cosmetic; `pytest-asyncio 0.26` upstream. Track for future upgrade. |
| R-13 | App must boot without a database (lazy engine) | **[RESOLVED]** | `connection.py` lazy `get_engine()` + `main.py` lifespan only disposes |
| R-14 | CSRF: cross-site browser POST must be rejected without breaking curl/tests | **[RESOLVED]** | `main.py` `origin_check` middleware (403 only when an `Origin` header is present and not allow-listed); verified by auth smoke `cross-origin POST 403` |
| R-15 | Refresh-token replay must revoke the whole family | **[RESOLVED]** | `auth_service` rotation + `family_id`, forced commit before raising; verified `replayed refresh token 401` / `family revoked 401` |
| R-16 | Password reset must not leak account existence | **[RESOLVED]** | identical generic 200 for known/unknown email; verified |
| R-17 | Rate limiting on login/reset | **[RESOLVED]** | in-memory sliding window; verified `rate limit → 429 after 5` (per-process only — documented tradeoff) |
| R-18 | Video upload: MIME/size must be validated server-side, path traversal safe | **[RESOLVED]** | `services/storage.py` `_sniff` + caps + `read_local`; verified in clinical smoke |
| R-19 | Frontend hardening type-check/lint/build reported clean (2026-11-10) | **[RESOLVED]** 2026-11-11 | Re-ran in Task H: `type-check` 0, `lint` 0 (5 unused-import **warnings** only), `build` 0. Nothing to fix |
| R-20 | `security.py` called `PasswordHash.from_argon2id()` — a method that does not exist on pwdlib 0.2 → every login/verify would raise `AttributeError`. Also: `argon2-cffi` had **zero dependents**, so a clean install would not have included it. | **[RESOLVED]** 2026-11-11 | Switched to `PasswordHash.recommended()` → `Argon2Hasher`, with a clear `RuntimeError` if `argon2-cffi` is missing. Same algorithm ⇒ existing hashes still verify. Verified: `hasher: Argon2Hasher`, `tests/test_auth.py` 8/8 |
| R-21 | Alembic 1.20 `render_item` hook silently dropped columns (empty `create_table`) | **[RESOLVED]** 2026-11-11 | Hook removed; alembic renders `app.database.base.GUID()` natively. Caught by `check_migration_order.py` + column diff (0 mismatches) |
| R-22 | `conditions ⇄ exercises` FK cycle makes autogenerate emit FKs before the referenced table exists | **[RESOLVED]** 2026-11-11 | create-table order hand-adjusted (`users` first); cycle FK re-added after `exercises` via `op.batch_alter_table('conditions').create_foreign_key(...)`; `downgrade()` drops conditions → exercises → users |
| R-23 | mediapipe **1.2.2** has no `mediapipe.python.solutions` — the usual `PoseLandmark.*` name constants are simply gone, so landmark-name typos cannot be caught by an import | **[RESOLVED]** 2026-11-11 | Topology declared in `schemas/landmarks.py` (33 names + aliases + `landmark_index()`); `ExerciseDefinition` validates **every** referenced landmark name at YAML load time. Caught 4 real typos (`left_hand`, `right_hand`, `left_toe` do not exist) before any inference ran |
| R-24 | Planned `{result: …}` wrapper for `/analyze` would have broken the backend silently | **[RESOLVED]** 2026-11-11 | `backend/app/api/v1/ai.py:155` does `output = resp.json()` and nests it via `resource("analysis", output)` → **`data.analysis.*`**; a wrapper would surface as `data.analysis.result.*`. `AnalyzeResponse` deleted — the *engine* returns a **flat** `AnalysisResult` (asserted in `ai-engine/tests/test_api.py`; the full round trip is asserted in `backend/tests/test_ai_engine_integration.py`) |
| R-26 | `frontend-api-contract.md` §12 showed `/ai/analyze` returning **flat** `data.jointAngles`, contradicting the backend's own `resource("analysis", …)` envelope | **[RESOLVED]** 2026-11-11 | Backend is consistent with all 28 other `resource(...)` call sites, so the **doc** was wrong: §12 example now nests under `data.analysis`, and the health line now shows `data: {status, modelVersion}`. Caught by the new live integration test, not by reading |
| R-25 | `requirements.txt` declared **pandas** (nothing imports it) while **PyYAML** is imported directly by `exercises/registry.py` and was only transitive | **[RESOLVED]** 2026-11-11 | pandas removed (re-add when `datasets/` lands); `pyyaml>=6.0,<7` declared explicitly |

---

## SECTION 10 — NEXT DEVELOPMENT ACTIONS

> **Tasks A–G are COMPLETE and VERIFIED (2026-11-11).** The original interruption point
> (`analytics.py` written 00:51 with `_accessible_patient` unwired, after `tmp_smoke_apps.py`
> failed 4 assertions at 00:50) has been fully closed out — see Section 9 for the resolutions.
> Task G added the AI engine foundation; `ai-engine/CURRENT_STATUS.md` holds its own snapshot.

### ✅ Task A — Alembic migrations — DONE
`backend/alembic.ini`, `backend/migrations/{env.py,script.py.mako,versions/5d9f8efcefca_initial_schema.py}`,
`backend/check_migration_order.py`.
Verified: FK order 0 misordered · SQLite `upgrade head` → 24 tables, 0 column mismatches ·
`downgrade base` + re-`upgrade` round-trip · `alembic current` = head · offline PG `--sql`
renders native `UUID` + 24 `CREATE TABLE`.
**Still outstanding: one real run against PostgreSQL (no PG/Docker in this environment).**

### ✅ Task B — Interruption bugs — DONE
`ws.py:124` → `user.status != "active"` · `analytics.py` → `_accessible_patient` in all 4
endpoints · 3 stale notification assertions corrected during the pytest port.

### ✅ Task C — Dependency hygiene — DONE
`greenlet`, `python-multipart`, `reportlab`, `aiosqlite` added; `passlib`/`bcrypt` removed;
`pwdlib[argon2]` unconditional (Docker runs 3.11, local runs 3.14). `pip install` exits 0.

### ✅ Task D — Smoke suites → pytest — DONE
`pytest.ini` (`testpaths=tests`, `asyncio_mode=auto`, **fixture + test loop scope = `module`**
because the SQLAlchemy async engine is loop-bound) · `tests/conftest.py` (forces a throwaway
SQLite `DATABASE_URL` *before* `app.core.config` is imported — a test run can never reach a real
DB; module-scoped seed fixture yielding the `seed_all()` result; module-scoped `client`/
`make_client` so cookies accumulate like the original scripts; autouse per-test rate-limit reset).
Four modules ported, `tmp_smoke_*.py`/`*.db` deleted.

### ✅ Task E — `.env.example` accuracy — DONE
Regenerated from `config.py`: 47 keys, all `Settings` fields, placeholders only,
`ACCESS_TOKEN_EXPIRE_MINUTES` corrected 60 → 15. Verified via `Settings(_env_file=…)`.

### ✅ Task F — Backend verification gate — PASSED (2026-11-11)
| Step | Result |
|---|---|
| `pip install -r requirements.txt` | exit **0** |
| `alembic upgrade head` (SQLite) | exit **0**, `current` = `5d9f8efcefca (head)` |
| schema vs models | 24 tables, missing NONE, extra NONE, **column mismatches NONE** |
| `pytest -v` | **34 passed, 0 failed** |
| boot `uvicorn app.main:app` | startup complete |
| `GET /health` | 200 `{"status":"healthy","service":"backend"}` |
| `GET /api/v1/health` | 200 `…{"database":"connected","version":"0.1.0"}` |

> Not covered by this gate (no tooling here): frontend `type-check`/`lint`/`build`,
> **real PostgreSQL migration**, **Docker/compose** (changes are written but unexecuted).

### ✅ Task G — AI engine foundation — DONE (2026-11-11)
Replaces item 5 of the old Task G list. Delivered in `ai-engine/` (isolated Python **3.13.2** venv):

| Piece | Detail |
|---|---|
| `pose/landmarker.py` | MediaPipe **Tasks** `PoseLandmarker` (1.2.2), lazy load, atomic model download, `PoseEstimatorError` → HTTP 503 |
| `schemas/landmarks.py` | 33-landmark names declared locally — `mediapipe.python.solutions` **no longer exists** in 1.x |
| `features/angles.py` | 3-D interior angles; an angle with a missing/low-visibility point is `None`, never `0` |
| `exercises/` | Pydantic `ExerciseDefinition` + YAML registry; **10 catalog files** whose `backend_condition_name`/`backend_exercise_title` match `backend/app/seed.py` **exactly** (asserted in tests); `id_map.json` ships empty on purpose |
| `analysis/` | identity-based recognition (never claims a motion classifier), phase bands (between bands = transition, not a snap), 3-valued rule evaluation, hysteresis/min-travel/duration-gated rep counter |
| `inference/` | `AnalysisEngine` + TTL, capped, per-exercise `SessionStore` |
| `api/` | `GET /health` + `POST /analyze` on **:8010** matching `backend/app/api/v1/ai.py` field-for-field, **flat** JSON response; `/api/v1/ai/{health,exercises,analyze-frame,analyze-landmarks,session/analyze}` |
| `evaluation/` | latency p50/p95 (nearest-rank), sklearn confusion matrix, SHA-256 `ModelRegistry` |
| `tests/` | **117 passed, 0 failed** (~6 s), incl. one real MediaPipe run on a blank frame asserting *"no person detected"* |

Evidence: `pytest -q` 117/117 · uvicorn boot · `GET /health` 200 (`ready`, `exerciseCount 10`) ·
`POST /analyze` multipart 200 flat payload with `jointAngles`/`overallAccuracy`/`feedback` ·
`analyze-landmarks` → `CORRECT` / `neutral` / `100.0` · 29/29 live contract checks
(`%TEMP%\opencode\verify_engine.py`).

Honest limitations baked into the design (not bugs): `thresholdsValidated: false` everywhere,
`recognitionConfidence: null`, `overallAccuracy: null` when nothing was decidable, towel-curl toe
criterion declared `kind: unobservable`, and `exerciseRecognized: false` until `id_map.json` is
filled from the seeded backend.

### Task I — Master prompt Stages 5–10 (2026-11-11 onward)
**Read [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) first** — it holds the per-stage task
tables. Audit findings that drive the plan:

- **MobiPhysio dataset is absent** (exhaustive search: no files, only this mention).
  Stage 5 therefore delivers a complete pipeline + documented expected layout, and must never
  report fixture metrics as clinical results.
- **`ai-engine/preprocessing/` and `training/` are empty `__init__.py` stubs**; torch not installed.
- **Frontend data layer is mock-driven**: only `auth.service.ts` + `api-client.ts` are live;
  `admin/analytics/appointment/doctor/exercise/patient/prescription/reports` services return
  `MOCK_*` unconditionally; **22 of 31 pages import `@/data/mock-data` directly**.
- **No WebSocket client exists in `frontend/`** (zero `new WebSocket`), though the backend relay
  is complete and tested.
- **`SkeletonOverlay` is decorative** — hardcoded coordinates and literal `ROM: 89°` /
  `Knee: 178°`; `ai.service.analyzeFrame()` returns zeros. Stage 6 must drive both from inference.
- **The WS relay trusts the client**: `pose_update` carries `repCount`/`jointAngles`/
  `postureAlert` from the browser into broadcast + `posture_detection_events`. Stage 7 must make
  the engine the source of truth.
- **No session pause/resume endpoint** despite `SESSION_PAUSED` existing and the store exposing
  `pauseSession`/`resumeSession`.
- **`README.md` is stale** — still documents the deleted `backend/{api,core,models,schemas,
  services,database}` dirs (R-11) and claims PyTorch/Pandas. Stage 10 rewrites it.

### Task H — REMAINING (carried over)
1. ~~**Git commit the remaining working tree (R-1)**~~ ✅ **DONE 2026-11-11** — `465c64b`
   (ai-engine) + `47e60d5` (backend, frontend, docs, MEMORY); tree clean.
2. **Populate `ai-engine/exercises/id_map.json`** from the seeded `exercises` table — without it
   every backend-driven `POST /analyze` returns `exerciseRecognized: false`.
3. **Run the verification gate against real PostgreSQL 16+** (`alembic upgrade head`) — the one
   genuinely unverified backend piece. Then `docker compose -f deployment/docker-compose.yml up --build`.
4. ~~Frontend gate: `npm run type-check && npm run lint && npm run build` in `frontend/` (R-19).~~
   ✅ **DONE 2026-11-11** — 0 / 0 (5 warnings) / 0.
5. Wire the 31 unwired frontend services; set `NEXT_PUBLIC_DEMO_MODE=false`; fix
   `ai.service.ts` hardcoded URL; replace the hardcoded `"Standby"` in
   `admin/system-status` with a real `GET /ai/health` call (the engine now answers it).
6. ~~Connect the engine to the live path.~~ ✅ **VERIFIED 2026-11-11** —
   `tests/test_ai_engine_integration.py` drives `POST /api/v1/ai/analyze` through a live
   engine (health → `ready`/`degraded`, flat analysis under `data.analysis`, `AIAnalysisRecord`
   persisted) and skips cleanly when no engine is up. Still to do: set backend
   `AI_MODEL_VERSION` = engine `MODEL_VERSION` (defaults are `unset` vs
   `pose-landmarker-full-0.1.0`), and teach the WS relay to use
   `POST /api/v1/ai/analyze-landmarks` for real-time posture events.
7. Clinical threshold sign-off for the 10 catalog files (physiotherapist, not engineering).
8. EmergencyContact CRUD, patient profile update, admin suspend/activate, AuditLog read API.
9. SMTP email backend (or explicitly document console-only for dev).
10. ~~Housekeeping: **R-9** (stale schema doc), **R-11** (dead legacy `backend/{api,core,…}` dirs),
    **R-10** (storage demo files).~~ ✅ **ALL THREE DONE 2026-11-11** — schema doc rewritten
    from `Base.metadata`, legacy dirs deleted, `backend/storage/` junk deleted + gitignored.

**Do NOT start** frontend regeneration, model rewrites, router rewrites, or duplicate
`__init__`/schema/model files. Everything above builds on what exists.

---

## SECTION 11 — DEVELOPMENT DECISIONS

| ID | Decision | Reasoning |
|---|---|---|
| D1 | **Frontend and backend remain separate deployables** | Independent scaling, separate security boundaries, contract-driven integration via `docs/api/frontend-api-contract.md`. |
| D2 | **AI engine is its own module** | Heavy CV/ML deps (MediaPipe, PyTorch, CUDA) must not burden the web tier; different runtime/Python version; independently maintainable and replaceable. |
| D3 | **FastAPI owns all backend APIs** | Async-native (fits async SQLAlchemy + WebSockets), Pydantic validation, OpenAPI for free, single language for API + validation. |
| D4 | **PostgreSQL is the primary relational store** | Relational integrity for clinical data, UUID PKs, JSON columns for telemetry, mature Alembic story. SQLite is used **only** for tests/smoke via `GUID` TypeDecorator portability. |
| D5 | **AI inference is separate from frontend rendering** | Frames never get processed in the browser; the browser streams to backend/AI so analysis is reproducible, auditable and server-trusted. |
| D6 | **Real-time metrics travel over an authenticated WebSocket** | `ws://…/ws/rehab/{session_id}` with a **one-time 60 s ticket** (or JWT / first-message auth) — no secrets in the URL, close codes 4401/4403/4404. |
| D7 | **Doctor authorization is enforced server-side** | Client `RouteGuard` is navigation UX only (documented in `route-config.ts` and README). Every router re-reads the user from DB and checks role + assignment. |
| D8 | **No Next.js `middleware.ts`** | Deliberate: role checks need DB-backed assignment lookups that edge middleware cannot do cheaply. Defense comes from backend authz + SameSite cookies + Origin check, not from hiding pages. |
| D9 | **Session reports derive from stored measurements** | `reports_service.generate_report()` is idempotent and computes correct/incorrect reps + rule-based `ai_insights` from `exercise_sessions` rows — reports are reproducible, not re-derived from video. |
| D10 | **Patient data protected by access control + consent** | `ensure_can_access_patient` (self / assigned doctor / admin), soft-delete, `disclaimerAccepted` on register, **no raw video stored** — only `PostureDetectionEvent` metadata. |
| D11 | **httpOnly cookie sessions, no tokens in JS** | XSS cannot read `pn_access`/`pn_refresh`; refresh tokens rotate with family reuse-detection; refresh path-scoped to `/api/v1/auth`. |
| D12 | **Envelope + camelCase wire format** | `schemas/common.CamelModel` + `ok()/resource()` so the backend matches `frontend/types/index.ts` exactly — the contract file is normative. |
| D13 | **Rate limiting is in-memory, per-process** | Zero infra dependency for dev; documented tradeoff — move to Redis if multi-process. |
| D14 | **Local-disk storage with HMAC signed URLs** | No S3 account needed for dev; `files.py` grants access by token+expiry, keeping private uploads unguessable. |
| D15 | **Seed script is idempotent** | Safe to run repeatedly; creates admin + 10 conditions/exercises that match the frontend `BODY_REGIONS` enum. |
| D16 | **`app/` package layout, not the legacy top-level dirs** | The legacy `backend/{api,core,…}` skeleton was superseded by `backend/app/**`; nothing imported it, and it has been **deleted** (R-11, 2026-11-11). |
| D17 | **Three-valued posture verdict, never two** | `CORRECT \| INCORRECT \| UNCERTAIN`. Telling a patient their posture is wrong when the camera never saw their hip is worse than saying nothing, so missing/low-confidence/unobservable evidence always yields `UNCERTAIN`, and `overallAccuracy` is `null` (not `0`) when nothing was decidable. |
| D18 | **Exercise recognition is identity-based, not motion classification** | No model has been trained, so recognition maps the caller's `exerciseId`/`exerciseKey` (+ `id_map.json`) onto the catalog and `recognitionConfidence` stays `null`. Claiming a classifier that does not exist would be a fabricated capability. |
| D19 | **Thresholds ship as explicitly unvalidated placeholders** | Every catalog band is geometrically plausible but clinically unsigned; `validation.status: requires_clinical_validation` + `thresholdsValidated: false` in every response. Replacing the numbers is a clinical act recorded in YAML, not code. |
| D20 | **Engine returns HTTP 200 for a well-formed but unrecognized analysis** | `backend/app/api/v1/ai.py` persists `AIAnalysisRecord` only on <400. An unresolved exercise is still a meaningful, auditable attempt (`exerciseRecognized: false`, `UNCERTAIN`), so refusing it with 422 would lose the record. |
| D21 | **Engine response to `/analyze` is flat; the backend nests it once** | The engine sends the bare `AnalysisResult`. The backend stores it in `data.analysis` via `resource("analysis", output)` (the same envelope as `data.user`/`data.exercise`), so a `{result: …}` wrapper from the engine would surface as `data.analysis.result.*`. |

---

## MAINTENANCE RULES (for every future session)

1. Read this file **before** touching the codebase.
2. Inspect actual source before assuming — prior chat summaries can be wrong (this recovery proved it: the backend was far more complete than reported, while the frontend contract wiring was far less complete).
3. Update Sections 7, 9 and 10 whenever meaningful work lands.
4. Record new dependencies, config changes, decisions and errors as they happen.
5. Never mark an item COMPLETED without running the verification for it.
6. If execution is interrupted (usage limit / crash / context loss), update this file with verified progress **before stopping**.
7. Update incrementally — do not rewrite the whole file.
8. Keep it detailed enough for another AI agent to continue **without** prior conversation context.
