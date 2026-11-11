# PHYSIO_NOVA Architecture Overview

```mermaid
graph TD
    Client["Frontend (Next.js 15 + React 19 + Shadcn UI)"]
    API["Backend Gateway (FastAPI + Pydantic)"]
    DB[("PostgreSQL Database (SQLAlchemy 2.0 + Alembic)")]
    CV["AI Engine (MediaPipe + OpenCV + PyTorch)"]

    Client -->|REST & WebSockets| API
    API -->|Async ORM / Migrations| DB
    Client -.->|Browser MediaDevices Webcam Frame Stream| CV
    CV -->|Pose Landmarks & Angular Metrics| API
```

## System Components

### 1. Frontend (`frontend/`)
- **Framework**: Next.js 15 (App Router), React 19, TypeScript
- **Styling**: Tailwind CSS, Shadcn UI, Framer Motion
- **State & Data**: Zustand (client UI state), TanStack Query (server state synchronization)
- **Computer Vision Input**: WebCam & Browser MediaDevices API
- **Analytics Visualization**: Recharts

### 2. Backend API (`backend/`)
- **Framework**: FastAPI (asynchronous, high performance)
- **Validation**: Pydantic v2
- **ORM & Migrations**: SQLAlchemy 2.0 (asyncpg), Alembic
- **Security**: JWT (PyJWT), Pwdlib / Bcrypt password hashing
- **Testing**: Pytest, HTTPX

### 3. AI Computer Vision Engine (`ai-engine/`)
- **Pose Detection**: MediaPipe Pose (33 3D skeletal landmarks)
- **Computer Vision**: OpenCV
- **Modeling**: PyTorch / Scikit-learn
- **Biomechanical Metrics**: Real-time Joint Angle Computation, Range of Motion (ROM), Repetition Counter, Postural Deviation Scoring

### 4. Database & Storage (`database/`)
- **RDBMS**: PostgreSQL
- **Migration Architecture**: Alembic async migrations
- **Documentation**: Normalized ER schemas and entity models

