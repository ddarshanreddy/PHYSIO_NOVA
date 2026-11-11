# Database Schema Design

**Authoritative sources — this file is a summary, not the source:**

| What | Where |
|---|---|
| Tables & columns (ORM) | `backend/app/models/**` |
| Applied schema (migration) | `backend/migrations/versions/5d9f8efcefca_initial_schema.py` |
| Environment / connection | `backend/app/core/config.py`, `app/database/connection.py` |
| Narrative overview | `MEMORY.md` → Section 5 |

If those disagree, they win over this document.

## Technology & conventions

- **PostgreSQL 16+** via `postgresql+asyncpg://` and **async SQLAlchemy 2.1**. The engine is
  created lazily, so the app boots without a database.
- **Primary keys** are `UUID` held through a `GUID` `TypeDecorator` (native `UUID` on PostgreSQL,
  `CHAR(36)` on SQLite — which is what the test suite runs on).
- **Base/mixins:** `UUIDPkMixin` (`id`), `TimestampMixin` (`created_at`, `updated_at`),
  `SoftDeleteMixin` (`deleted_at`). Constraint names are generated deterministically so Alembic
  can migrate them.
- **Soft delete** applies to `users`, `conditions`, `exercises`, `prescriptions` only.
- **JSON columns** carry structured clinical payloads (instructions, precautions, feedback
  events, analysis output) rather than child tables.
- **No raw video in the database.** `exercise_videos` stores a `storage_key`; bytes live in the
  object store (`STORAGE_BACKEND=local|s3`).

## Shape

**23 tables = 18 domain + 5 supporting** (23 model classes plus the base/mixins).

### Identity & accounts

| Table | Purpose | Notable columns |
|---|---|---|
| `users` | one row per person | `email` UNIQUE, `password_hash`, `role` (`patient`/`doctor`/`admin`), `status`, `is_verified`, soft delete |
| `doctor_profiles` | doctor details | `user_id` UNIQUE, `registration_number` UNIQUE, `verification_status`/`notes`, `verified_at`/`verified_by_id` |
| `patient_profiles` | patient details | `user_id` UNIQUE, `age`, `gender`, `emergency_contact`, `medical_history_notes` |
| `admin_profiles` | admin details | `user_id` UNIQUE, `title` — model only, no API |
| `emergency_contacts` | contacts per patient | → `patient_profiles`, `is_primary` — model only, no API |
| `refresh_tokens` | JWT refresh rotation | `jti` UNIQUE, `family_id` (reuse detection), `expires_at`, `revoked_at` |
| `password_reset_tokens` | reset flow | `token_hash` UNIQUE, `expires_at`, `used_at` |

### Catalog

| Table | Purpose | Notable columns |
|---|---|---|
| `conditions` | clinical conditions | `name` UNIQUE, `body_region`, `recommended_exercise_id` → `exercises`, JSON lists (instructions, precautions, contraindications, goals) |
| `exercises` | exercise library | → `conditions`, `created_by_id` → `users`, `target_reps/sets/duration_seconds`, `difficulty`, JSON arrays (posture guidelines, mistakes, correction prompts) |
| `exercise_videos` | uploaded demos | → `exercises`, `storage_key`, `mime_type`, `size_bytes`, `is_primary` |

> `conditions ⇄ exercises` is a **mutually dependent FK cycle** (`conditions.recommended_exercise_id`
> → `exercises`, `exercises.condition_id` → `conditions`). SQLAlchemy cannot sort it away and
> autogenerate emits the FKs too early, so the migration creates `users` first and re-adds the
> cycle FK afterwards via `op.batch_alter_table('conditions').create_foreign_key(...)`.

### Care delivery

| Table | Purpose | Notable columns |
|---|---|---|
| `doctor_patient_assignments` | doctor ↔ patient link | `is_active`, → `conditions`, date range |
| `prescriptions` | course of care | → patient/doctor/condition, `status` Active/Completed/Paused, `frequency_per_week`, `duration_weeks` |
| `prescription_exercises` | exercises inside a prescription | → `prescriptions`, `target_reps/sets`, `order_index` |
| `appointments` | scheduling | → patient/doctor, `date_time`, `status`, `meeting_url` |
| `doctor_reviews` | doctor's plan review | → prescription, `review_notes` — model only, no API |
| `notifications` | user inbox | `type`, `title`, `body`, `data` JSON, `is_read` |

### Sessions & AI

| Table | Purpose | Notable columns |
|---|---|---|
| `exercise_sessions` | one performed exercise | → patient/exercise/prescription, `status`, `reps_completed`/`reps_target`, `accuracy_score`, ROM, `feedback_events` JSON |
| `session_exercises` | ordered exercises in a session | → session/exercise/prescription_exercise, per-item reps/accuracy/status |
| `posture_detection_events` | posture/rep events | → session/exercise, `event_type`, `severity`, `joint`, `rep_index`, `details` JSON — **no raw video** |
| `ai_analysis_records` | every inference attempt | → session/patient, `model_version`, `input_meta`/`output` JSON, `duration_ms`; indexed on `(patient_id, created_at)` |
| `progress_reports` | per-session report | → session, `version`, correct/incorrect reps, `posture_accuracy`, `ai_insights`, `therapist_sign_off` |
| `doctor_feedback` | doctor's report notes | → `progress_reports`, **append-only** |

### Audit

| Table | Purpose | Notable columns |
|---|---|---|
| `audit_logs` | who did what | `actor_id`, `action`, `resource_type`/`resource_id`, `ip_address`, `user_agent`, `details` JSON — write-only, no read endpoint |

## Applying the schema

```bash
cd backend
alembic upgrade head              # single migration: 5d9f8efcefca_initial_schema
alembic revision --autogenerate -m "msg"
python check_migration_order.py   # FK create-order validator
```

`Base.metadata.create_all` is **not** called by the application — only by the test suite.
`database/migrations/README.md` documents Alembic's own workflow.

> **Known gap:** the migration has been verified against SQLite and in offline (`--sql`) mode
> against PostgreSQL dialect, but `alembic upgrade head` against a real PostgreSQL 16 instance
> has not been executed in this environment (no server available). That run is still outstanding.
