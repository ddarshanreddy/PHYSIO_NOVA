# PHYSIO_NOVA Developer Setup Guide

## Prerequisites
- **Node.js**: v20+ or v24+ (verified with Node.js v24.15.0 & npm 11.12.1)
- **Python**: 3.11+ recommended (tested on Python 3.14.4)
- **Git**: 2.40+ (verified with git 2.53.0)

## Quick Start

### 1. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
The frontend will be accessible at: `http://localhost:3000`

### 2. Backend Setup
```bash
cd backend
python -m venv .venv

# Windows PowerShell:
.venv\Scripts\Activate.ps1

# Install dependencies:
pip install -r requirements.txt

# Start FastAPI development server:
uvicorn app.main:app --reload --port 8000
```
API Documentation will be accessible at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 3. AI Engine Environment
For AI development and training:
```bash
cd ai-engine
# Dedicated virtual environment (Python 3.10 or 3.11 recommended for MediaPipe/CUDA PyTorch):
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

