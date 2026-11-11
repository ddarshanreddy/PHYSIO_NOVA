# PHYSIO_NOVA Frontend ↔ Backend API Contract

> **Status:** Proposed contract for the independently developed FastAPI backend.
> **Consumer:** `frontend/services/api-client.ts` and the service layer under `frontend/services/`.
> **Scope:** Documents the endpoints, payloads, authorization rules and error shapes the frontend is built to consume. No backend implementation is implied by this document.

---

## 1. Conventions

| Item | Value |
|---|---|
| Base URL | `NEXT_PUBLIC_API_URL` (default `http://localhost:8000/api/v1`) |
| WebSocket URL | `NEXT_PUBLIC_WS_URL` (default `ws://localhost:8000/ws`) |
| Content type | `application/json; charset=utf-8` (except uploads: `multipart/form-data`) |
| Credentials | Cookie-based sessions — the frontend sends `credentials: "include"` on **every** request |
| CORS | Backend must allow the frontend origin with `Access-Control-Allow-Credentials: true` |
| Timestamps | ISO 8601 UTC strings (`2026-11-10T09:30:00Z`) |
| IDs | Opaque strings (UUIDs recommended) |

### 1.1 Success envelope

All JSON responses (success and error) use:

```json
{
  "success": true,
  "message": "Optional human-readable summary",
  "data": { }, // endpoint-specific payload; may be null
  "timestamp": "2026-11-10T09:30:00Z"
}
```

The TypeScript shape is `ApiResponse<T>` in `frontend/types/index.ts` and is what `apiClient<T>()` returns.

### 1.2 Error envelope

Errors follow FastAPI's native format (the client parses `detail` first, then `message`/`error`):

```json
{
  "detail": "Human-readable error, or a list of field validation errors"
}
```

HTTP status codes:

| Code | Meaning | Frontend behavior |
|---|---|---|
| `400` | Validation / bad request | Inline form error |
| `401` | Unauthenticated or expired session | Global session-expiry broadcast → redirect to `/login?reason=session-expired` (except on `/auth/login`) |
| `403` | Authenticated but wrong role / not verified | Inline error; route guards redirect portals |
| `404` | Resource not found | Not-found state |
| `409` | Conflict (e.g. duplicate email) | Inline form error |
| `413` | Payload too large (upload) | Inline upload error |
| `422` | Pydantic validation error | Field errors joined into one message |
| `429` | Rate limited | Inline error with retry hint |
| `5xx` | Server error | Generic error state with retry |
| timeout (client, 15 s) | No response | "Request timed out" error |

### 1.3 Authentication model

- The backend issues JWTs **exclusively as `httpOnly`, `Secure` (in production), `SameSite=Lax` cookies** on login/refresh. Tokens are never returned in a JS-readable body and are never stored in `localStorage` by the frontend.
- Recommended cookie pair: a short-lived **access token cookie** (~15 min) plus a longer-lived **refresh token cookie** (`/api/v1/auth/refresh` path-scoped, ~7–30 days).
- `POST /api/v1/auth/refresh` rotates the cookies. The frontend calls it opportunistically; a `401` from any request triggers the client-side session-expiry flow.
- **The backend must authorize every protected request independently** (cookie signature + role claim + resource ownership). Frontend role state is navigation UX only and is trivially forgeable.

### 1.4 Authorization matrix

| Role | Cookie claim | Portals |
|---|---|---|
| `patient` | `role=patient` | `/patient/**` |
| `doctor` | `role=doctor` | `/doctor/**` |
| `admin` | `role=admin` | `/admin/**` |

Role hierarchy: `admin` may access doctor/patient read endpoints where explicitly noted; doctors may access only their assigned patients; patients may access only their own records.

### 1.5 Pagination

List endpoints accept `?page=1&page_size=20` (defaults `page=1`, `page_size=20`, `page_size` max `100`) and return:

```json
{
  "items": [ /* ... */ ],
  "page": 1,
  "page_size": 20,
  "total": 137,
  "total_pages": 7
}
```

---

## 2. Shared object schemas

### User (all roles)

```ts
{
  id: string;
  email: string;
  fullName: string;
  role: "patient" | "doctor" | "admin";
  phone?: string;
  avatarUrl?: string;
  createdAt: string;      // ISO
  isVerified: boolean;    // doctors: license approved by admin
}
```

### DoctorProfile extends User

```ts
{ qualification, registrationNumber, specialization, experienceYears, clinicName, activePatientsCount }
```

### PatientProfile extends User

```ts
{ age, gender?, emergencyContact, assignedDoctorId?, assignedDoctorName?,
  assignedConditionId?, primaryCondition?, medicalHistoryNotes?,
  treatmentStartDate?, recoveryMilestonePercent? }
```

Additional domain objects used by the endpoints below (`Exercise`, `Prescription`, `ExerciseSession`, `SessionReport`, `Appointment`, analytics payloads) match the TypeScript interfaces in `frontend/types/index.ts` — that file is the normative schema reference for non-auth objects.

---

## 3. Authentication (`/api/v1/auth`)

All are public unless noted. Passwords: minimum 8 chars server-side (frontend enforces 6 for demo UX; backend is authoritative).

### POST `/api/v1/auth/register/patient`

Public. Creates a patient account.

**Request**

```json
{
  "fullName": "Eleanor Vance",
  "email": "eleanor.vance@example.com",
  "password": "••••••••",
  "phone": "+1-555-0142",
  "age": 34,
  "gender": "Female",
  "emergencyContact": "James Vance (Spouse) +1-555-0193",
  "medicalHistoryNotes": "Prior ACL reconstruction (2022)",
  "disclaimerAccepted": true
}
```

**Response** `201` → `ApiResponse<{ user: User }>` — either auto-issues the session cookie or returns `user: null` (verify-email flows); the frontend logs in explicitly if `user` is null.

**Errors:** `400` (disclaimer not accepted), `409` (email taken), `422` (validation).

### POST `/api/v1/auth/register/doctor`

Public. Creates a doctor account **pending admin verification** (`isVerified: false`).

**Request**

```json
{
  "fullName": "Dr. Marcus Vance, PT, OCS",
  "email": "marcus.vance@physionova.health",
  "password": "••••••••",
  "phone": "+1-555-0101",
  "qualification": "Master of Physical Therapy, OCS",
  "registrationNumber": "PT-NY-771203",
  "specialization": "Orthopedic Rehabilitation",
  "experienceYears": 9,
  "clinicName": "Brooklyn Sports Physiotherapy",
  "disclaimerAccepted": true
}
```

**Response** `201` → `ApiResponse<{ user: User | null }>` with message "verification pending" when immediate login is not allowed.

**Errors:** `400`, `409`, `422`.

### POST `/api/v1/auth/login`

Public. Rate-limited (e.g. 5 attempts/minute/IP).

**Request**

```json
{ "email": "sarah.jenkins@physionova.health", "password": "••••••••" }
```

> The frontend does **not** send a role — the role comes from verified credentials.

**Response** `200`:

```json
{
  "success": true,
  "data": {
    "user": { "id": "doc-1", "role": "doctor", "...": "..." },
    "expires_in": 900
  },
  "timestamp": "..."
}
```

Sets: access-token cookie + refresh-token cookie.

**Errors:** `401` invalid credentials (no session-expiry broadcast for this route), `403` doctor not yet verified, `429` rate limited.

### POST `/api/v1/auth/logout`

Auth. Clears the session cookies (idempotent).

**Response** `200` → `ApiResponse<null>`.

### GET `/api/v1/auth/me`

Auth (any role). Returns the current session's user; used by `authService.getCurrentUser()` on app boot.

**Response** `200` → `ApiResponse<{ user: User }>`.
**Errors:** `401` no/expired session.

### POST `/api/v1/auth/refresh`

Auth (refresh cookie). Rotates cookies and returns the refreshed user.

**Response** `200` → `ApiResponse<{ user: User; expiresIn: number }>`.
**Errors:** `401` refresh token invalid → frontend clears session.

### POST `/api/v1/auth/forgot-password`

Public. Always returns success for unknown emails (no account enumeration).

**Request:** `{ "email": "user@example.com" }`
**Response** `200` → `ApiResponse<null>` with generic message; email contains a one-time reset link (`/reset-password?token=...`).

### POST `/api/v1/auth/reset-password`

Public. One-time token, single use, TTL ~30 min.

**Request**

```json
{ "token": "one-time-reset-token", "newPassword": "••••••••" }
```

**Response** `200` → `ApiResponse<null>`; should invalidate all existing sessions for the user.
**Errors:** `400` invalid/expired token, `422` password too weak.

---

## 4. Doctors (`/api/v1/doctors`)

Auth: `doctor` (admin where noted). All resources scoped to the authenticated doctor.

| Endpoint | Auth | Description |
|---|---|---|
| `GET /doctors/me` | doctor | Full `DoctorProfile` incl. `activePatientsCount` |
| `GET /doctors/patients` | doctor | Paginated patients assigned to this doctor |
| `GET /doctors/patients/{patient_id}` | doctor | Patient detail; `404` if not assigned (avoid leaking existence: return `404`, not `403`) |
| `POST /doctors/patients/{patient_id}/assignments` | doctor | Assign/adjust a condition or prescription program |
| `GET /doctors/dashboard` | doctor | Aggregate KPIs: total/active patients, patients exercising now, pending reports, upcoming appointments, weekly adherence, average posture accuracy, completion trend, condition distribution (shape: `DoctorAnalytics` in `types/index.ts`) |

**POST `/doctors/patients/{patient_id}/assignments` request**

```json
{
  "conditionId": "cond-lumbar-herniation",
  "exerciseIds": ["ex-1", "ex-2"],
  "notes": "Phase 1 — gentle ROM only",
  "startDate": "2026-11-10"
}
```

**Response** `201` → `ApiResponse<{ assignment: object }>`.

**Errors:** `401`, `403` (role), `404` (patient/condition), `422`.

---

## 5. Patients (`/api/v1/patients`)

Auth: `patient` for `/patients/me`, `/patients/dashboard` and the personal collections (own records only); `doctor`/`admin` may read `/patients/{patient_id}/…` where assigned.

| Endpoint | Auth | Description |
|---|---|---|
| `GET /patients/me` | patient | Full `PatientProfile` |
| `GET /patients/conditions` | patient | Conditions assigned to the patient (`PhysiotherapyCondition[]`) |
| `GET /patients/exercises` | patient | Exercises currently prescribed to the patient |
| `GET /patients/prescriptions` | patient | Prescriptions with status (`Prescription[]`) |
| `GET /patients/dashboard` | patient | KPIs + weekly progress (shape: `PatientAnalytics` in `types/index.ts`) |

**Errors:** `401`, `403` (accessing another patient's data), `404`.

---

## 6. Exercises (`/api/v1/exercises`)

| Endpoint | Auth | Description |
|---|---|---|
| `GET /exercises` | any authenticated | Paginated library; optional filters `?condition_id=&body_region=&difficulty=&q=` |
| `GET /exercises/{exercise_id}` | any authenticated | Full `Exercise` incl. posture guidelines and correction prompts |
| `POST /exercises` | doctor | Create library exercise |
| `POST /exercises/{exercise_id}/videos` | doctor | Attach demonstration video |

**POST `/exercises` request** (shape mirrors `Exercise`):

```json
{
  "title": "Scapular Retraction",
  "conditionId": "cond-neck-pain",
  "bodyRegion": "Cervical Spine",
  "description": "...",
  "targetMuscles": ["Middle trapezius"],
  "targetReps": 12,
  "targetSets": 3,
  "targetDurationSeconds": 180,
  "difficulty": "Beginner",
  "postureGuidelines": ["Keep ribs down"],
  "commonMistakes": ["Shrugging shoulders"],
  "correctionPrompts": ["Pull shoulder blades back"]
}
```

**POST `/exercises/{exercise_id}/videos`** — `multipart/form-data`:

- `file`: video, `video/*` MIME, **≤ 500 MB**, server must re-validate type and size and store outside the web root.
- Optional `isPrimary: boolean`.

**Response** `201` → `ApiResponse<{ exercise: Exercise }>`.
**Errors:** `400`/`413` (file), `403` (role), `404`, `422`.

---

## 7. Sessions (`/api/v1/sessions`)

Auth: `patient` creates/completes own sessions; `doctor` may read assigned patients' sessions.

| Endpoint | Auth | Description |
|---|---|---|
| `POST /sessions` | patient | Begin a session |
| `GET /sessions/{session_id}` | owner/assigned doctor | Session detail + telemetry summary |
| `POST /sessions/{session_id}/complete` | owner | Finalize with results |
| `GET /patients/{patient_id}/sessions` | owner or assigned doctor | Paginated session history |

**POST `/sessions` request**

```json
{
  "exerciseId": "ex-1",
  "prescriptionId": "rx-9"
}
```

**Response** `201` → `ApiResponse<{ session: ExerciseSession }>` (`status: "in_progress"`).

**POST `/sessions/{session_id}/complete` request**

```json
{
  "repsCompleted": 12,
  "accuracyScore": 91.5,
  "durationSeconds": 184,
  "postureStabilityScore": 88,
  "rangeOfMotionMin": 42.1,
  "rangeOfMotionMax": 78.4,
  "feedbackEvents": ["Shoulders elevated — corrected"],
  "status": "completed"
}
```

**Response** `200` → `ApiResponse<{ session: ExerciseSession }>` — also emits a report for doctor review.
**Errors:** `401`, `403` (not the owner), `404`, `409` (already completed), `422`.

---

## 8. Reports (`/api/v1/reports`)

Auth: `doctor` (own patients) or `admin`; `patient` may read reports about themselves.

| Endpoint | Auth | Description |
|---|---|---|
| `GET /reports` | doctor/admin | Paginated; filters `?patient_id=&therapist_sign_off=&from=&to=` |
| `GET /reports/{report_id}` | involved party | Full `SessionReport` |
| `GET /reports/{report_id}/export` | involved party | PDF/CSV download (`Content-Disposition: attachment`) |

**Errors:** `401`, `403`, `404`.

---

## 9. Analytics (`/api/v1/analytics`)

Auth: `patient` (own), `doctor` (assigned), `admin` (any).

| Endpoint | Description |
|---|---|
| `GET /analytics/patients/{patient_id}` | Combined analytics (`PatientAnalytics`) |
| `GET /analytics/patients/{patient_id}/daily?date=YYYY-MM-DD` | Single-day breakdown |
| `GET /analytics/patients/{patient_id}/weekly?week_start=YYYY-MM-DD` | Week rollup |
| `GET /analytics/patients/{patient_id}/monthly?month=YYYY-MM` | Month rollup |

**Response** `200` → `ApiResponse<{ analytics: ... }>` (see `PatientAnalytics`).
**Errors:** `401`, `403` (not assigned / not self), `404`, `422` (bad date).

---

## 10. Appointments (`/api/v1/appointments`)

Auth: `patient` (own), `doctor` (own schedule), `admin` (all).

| Endpoint | Auth | Description |
|---|---|---|
| `GET /appointments` | any | Paginated; filters `?status=&from=&to=&patient_id=` (patient_id restricted to assigned for doctors) |
| `POST /appointments` | doctor (create), patient (request) | Schedule an appointment |

**POST request**

```json
{
  "patientId": "pat-1",
  "dateTime": "2026-11-14T15:30:00Z",
  "type": "Virtual Telehealth",
  "notes": "Week 4 review"
}
```

**Response** `201` → `ApiResponse<{ appointment: Appointment }>`.
**Errors:** `401`, `403`, `404`, `409` (slot taken), `422`.

---

## 11. Notifications (`/api/v1/notifications`)

Auth: any authenticated user (own notifications only).

| Endpoint | Description |
|---|---|
| `GET /notifications` | Paginated; `?unread=true` supported |
| `PATCH /notifications/{notification_id}/read` | Mark as read (idempotent) |

**PATCH request:** `{ "read": true }` (default `true`).
**Response** `200` → `ApiResponse<{ notification: object }>`.
**Errors:** `401`, `403` (another user's notification), `404`.

---

## 12. AI Engine (`/api/v1/ai`)

Auth: `patient` or `doctor` (analysis is billed/quota-tracked per user).

| Endpoint | Description |
|---|---|
| `POST /ai/analyze` | Server-side pose/posture analysis of an uploaded frame or session segment |
| `GET /ai/health` | Inference engine health (any authenticated user) |

**POST `/ai/analyze` request** — `multipart/form-data`:

- `sessionId` (string, optional)
- `frame` (image/jpeg or image/png, ≤ 10 MB) **or** `frames` (multiple)
- `exerciseId` (string)

**Response** `200` (the same `resource("<name>", …)` envelope every other
single-resource endpoint uses — the analysis sits under `data.analysis`):

```json
{
  "success": true,
  "data": {
    "analysis": {
      "jointAngles": [ { "joint": "knee", "currentAngle": 87.2, "targetAngleMin": 80, "targetAngleMax": 100, "isOptimal": true } ],
      "overallAccuracy": 92.4,
      "feedback": ["Knee tracking over toe — reduce depth"]
    }
  },
  "timestamp": "..."
}
```

**GET `/ai/health` response:** `data: { "status": "ready" | "degraded" | "offline", "modelVersion": "..." }`.

**Errors:** `401`, `413` (frame too large), `422`, `503` (model unavailable).

---

## 13. WebSocket telemetry

`ws://<host>/ws/rehab/{session_id}?token=...`

- Authenticate with a short-lived ticket (query param or first-message auth) — never long-lived JWTs in URLs.
- Server → client events: `posture_feedback`, `rep_count`, `angle_update`, `session_state`.
- Client → server events: `heartbeat`, `client_frame_meta` (frames themselves stay client-side unless server-side inference is enabled).

---

## 14. Frontend integration notes

1. **Single entry point:** all HTTP goes through `apiClient<T>(endpoint, options)` in `frontend/services/api-client.ts` (timeout, envelope parsing, 401 broadcast, `credentials: "include"`). Components must not call `fetch` directly or hardcode URLs.
2. **Demo isolation:** with `NEXT_PUBLIC_DEMO_MODE=true` the service layer short-circuits to bundled mock data (`frontend/data/mock-data.ts`) and makes **no** network calls. Setting it to `false` activates the live paths described here without touching components.
3. **Session expiry:** any `401` (except `/auth/login`) dispatches `physionova:session-expired`; the auth store clears state and `RouteGuard` redirects to `/login?reason=session-expired&next=<original-url>`.
4. **No tokens in JS:** the frontend never reads or stores JWTs. If the backend cannot use cookies, it must document the alternative here before integration — bearer-token-in-localStorage is explicitly rejected by this contract.
5. **Server-side enforcement:** route guards and role flags are UX. Every endpoint above must validate the cookie/JWT, the role claim, and resource ownership server-side.
