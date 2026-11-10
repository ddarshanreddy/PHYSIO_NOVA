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
- **Backend**: FastAPI 0.162.3, Uvicorn 0.54.0, SQLAlchemy 2.1.8, Pydantic 2.14.3
- **Git**: Initialized with comprehensive `.gitignore`
