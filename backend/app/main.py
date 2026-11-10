from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

app = FastAPI(
    title="PHYSIO_NOVA API",
    description="Backend API for AI-Powered Physiotherapy Rehabilitation Platform",
    version="0.1.0",
)

# CORS configuration
origins = os.getenv("CORS_ORIGINS", '["http://localhost:3000"]').strip("[]").replace('"', '').split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != [''] else ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "app": "PHYSIO_NOVA API",
        "status": "online",
        "version": "0.1.0"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "backend"
    }
