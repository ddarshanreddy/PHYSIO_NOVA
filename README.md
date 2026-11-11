# PHYSIO_NOVA

> **AI-Powered Physiotherapy Rehabilitation & Real-Time Biomechanical Telemetry Platform**

PHYSIO_NOVA is an intelligent rehabilitation platform designed to guide patients through physiotherapy exercises, analyze posture and range of motion (ROM) in real time via computer vision, and deliver objective progress metrics to therapists.

---

## Architecture Overview

```
PHYSIO_NOVA/
│
├── frontend/                 # Next.js 15 App Router, React 19, TypeScript, Tailwind CSS, Shadcn UI
│   ├── app/                  # App Router pages and layout
│   ├── components/           # Reusable UI components (Shadcn UI)
│   ├── hooks/                # Custom React hooks (Camera/MediaDevices)
│   ├── lib/                  # Utilities (clsx, twMerge)
│   ├── services/             # API client and service wrappers
│   ├── store/                # Zustand global state management
│   ├── types/                # TypeScript interface definitions
│   ├── public/               # Static assets
│   ├── styles/               # Global styles & Tailwind configuration
│   ├── package.json          # Frontend dependencies and scripts
│   └── .env.example          # Frontend environment variables template
│
├── backend/                  # FastAPI asynchronous REST & WebSocket API
│   ├── app/                  # Application core & entrypoints
│   ├── api/                  # API routes and endpoints
│   ├── core/                 # Settings, configuration, and security
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic data validation schemas
│   ├── services/             # Business logic layer
│   ├── database/             # PostgreSQL session and connection managers
│   ├── tests/                # Pytest integration & unit test suite
│   ├── requirements.txt      # Python backend dependencies
│   └── .env.example          # Backend environment variables template
│
├── ai-engine/                # Computer Vision & Machine Learning Pipeline
│   ├── datasets/             # Annotated pose and exercise motion datasets
│   ├── models/               # Trained models, checkpoints, and weights (.gitignored)
│   ├── preprocessing/        # Video frame extraction and normalization
│   ├── training/             # PyTorch / Scikit-learn training pipelines
│   ├── inference/            # MediaPipe real-time pose tracking & angle computation
│   ├── evaluation/           # ROM accuracy and deviation benchmarking
│   ├── requirements.txt      # Isolated AI engine dependencies
│   └── .env.example          # AI engine environment variables template
│
├── database/                 # Schema definitions & migrations
│   ├── migrations/           # Alembic database migration scripts
│   └── documentation/        # ERD documentation and schema specifications
│
├── docs/                     # Technical documentation
│   ├── architecture/         # Architectural design & component flow
│   ├── api/                  # API endpoints and payload schemas
│   └── development/          # Developer onboarding and setup guide
│
├── deployment/               # Containerization & deployment manifests
│   ├── Dockerfile.frontend   # Next.js multi-stage build container
│   ├── Dockerfile.backend    # FastAPI lightweight container
│   └── docker-compose.yml    # Local multi-service orchestration
│
├── .gitignore                # Multi-stack gitignore (Node, Python, AI models, env)
└── README.md                 # Project root documentation
```

---

## Tech Stack

| Module | Technologies |
|---|---|
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Shadcn UI, Framer Motion, Lucide React, Zustand, TanStack Query, Recharts, React Hook Form, Zod, React Webcam |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.0 (asyncpg), Alembic, Pydantic v2, PyJWT, Pwdlib/Bcrypt, Pytest, HTTPX |
| **AI Engine** | MediaPipe, OpenCV, PyTorch, NumPy, Pandas, Scikit-learn, Pillow, Matplotlib |
| **Database** | PostgreSQL 16+ |
| **DevOps** | Docker, Docker Compose |

---

## Environment Variables

Copy each `.env.example` to `.env` in its respective module directory:

### 1. Frontend (`frontend/.env.example`)
| Variable | Description | Default |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Base URL for FastAPI backend | `http://localhost:8000/api/v1` |
| `NEXT_PUBLIC_WS_URL` | WebSocket URL for real-time telemetry | `ws://localhost:8000/ws` |
| `NEXT_PUBLIC_APP_NAME` | Client application display name | `PHYSIO_NOVA` |
| `NEXT_PUBLIC_DEMO_MODE` | `true` = bundled mock data & preview logins (no backend needed); `false` = live HTTP against FastAPI | `true` |

### 2. Backend (`backend/.env.example`)
| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://postgres:password@localhost:5432/physio_nova_dev` |
| `JWT_SECRET_KEY` | Secret key used to sign JWT tokens | *(generate random string)* |
| `FRONTEND_URL` | Frontend origin for CORS | `http://localhost:3000` |
| `CORS_ORIGINS` | Allowed CORS origins list | `["http://localhost:3000"]` |

### 3. AI Engine (`ai-engine/.env.example`)
| Variable | Description | Default |
|---|---|---|
| `MODEL_PATH` | Path to weights and serialized models | `./models` |
| `DATASET_PATH` | Path to exercise datasets | `./datasets` |
| `INFERENCE_DEVICE` | Inference hardware target (`cpu` or `cuda`) | `cpu` |

---

## Authentication & Role-Based Access Control

The frontend ships with a centralized auth architecture ready for the FastAPI backend:

- **Route guards** — `components/auth/route-guard.tsx` is applied once per portal via
  `app/{doctor,patient,admin}/layout.tsx`. Public pages (`/`, `/about`, `/accessibility`,
  `/login`, `/register`, `/forgot-password`) stay open; every other segment requires the
  matching authenticated role. Direct URL navigation and hard refreshes are covered, with a
  branded loading state during session resolution, redirects to `/login?next=<path>` when
  signed out (plus `reason=session-expired` when the backend invalidated the session), and
  redirection to the user's own dashboard on cross-portal access.
- **Auth service** — `services/auth.service.ts` exposes `login`, `registerPatient`,
  `registerDoctor`, `logout`, `getCurrentUser`, `refreshSession`, `requestPasswordReset`
  and `resetPassword`. Demo mode short-circuits to bundled identities; with
  `NEXT_PUBLIC_DEMO_MODE=false` the same calls hit the endpoints documented in
  **[docs/api/frontend-api-contract.md](docs/api/frontend-api-contract.md)**.
- **API client** — `services/api-client.ts` is the single HTTP entry point: env-driven base
  URL, 15 s timeout, response-envelope parsing, structured errors, `credentials: "include"`
  for httpOnly cookie sessions, and a `401` broadcast that drives the global session-expiry
  redirect.
- **Session state** — `store/use-auth-store.ts` tracks `loading | authenticated |
  unauthenticated`. In live mode no tokens touch `localStorage`; in demo mode only a
  non-sensitive hint (role + opaque id + expiry) is persisted for reload continuity.

> **Security model:** client-side roles and guards are navigation UX only. The backend must
> independently validate the session cookie/JWT and the role claim on every protected
> request. JWT secrets never ship to the browser.

---

## Development Commands

### Frontend

Navigate to `frontend/`:
```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Run TypeScript type check
npm run type-check

# Run linter
npm run lint

# Production build
npm run build

# Start production server
npm start
```

### Backend

Navigate to `backend/`:
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start FastAPI development server with hot-reload
python -m uvicorn app.main:app --reload --port 8000

# Run automated tests
pytest
```

### AI Engine

Navigate to `ai-engine/`:
```bash
# Create isolated environment (Python 3.10/3.11 recommended for MediaPipe/CUDA)
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Execution instructions will be provided as computer vision modules are implemented.

---

## Verification & Status

- **Node.js**: v24.15.0 | **npm**: 11.12.1
- **Frontend**: Next.js 15.5.29, React 19.0.0, TypeScript 5.7.3 (Production build verified)
- **Frontend hardening**: `npm run type-check` ✅ (0 errors) · `npm run lint` ✅ (0 errors) ·
  `npm run build` ✅ (32 pages, all doctor/patient/admin routes behind role guards)
- **API contract**: [docs/api/frontend-api-contract.md](docs/api/frontend-api-contract.md)
  (auth, doctors, patients, exercises, sessions, reports, analytics, appointments,
  notifications, AI endpoints with request/response and authorization rules)
- **Backend**: FastAPI 0.162.3, Uvicorn 0.54.0, SQLAlchemy 2.1.8, Pydantic 2.14.3
- **Git**: Initialized with comprehensive `.gitignore`

