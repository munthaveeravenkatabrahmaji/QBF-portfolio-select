"""
QBF Intelligence Platform — FastAPI Application
"""
import sys
import os

# Add platform root and backend to Python path
_current_dir = os.path.dirname(os.path.abspath(__file__))
_backend_dir = os.path.abspath(os.path.join(_current_dir, '..'))
_root_dir = os.path.abspath(os.path.join(_current_dir, '..', '..'))
for path in [_backend_dir, _root_dir]:
    if path not in sys.path:
        sys.path.insert(0, path)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine
from app.api import api_router

# Create all database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="QBF Intelligence Platform",
    description=(
        "Quantified Boolean Formula Solver with Difficulty Prediction, "
        "Intelligent Solver Portfolio Selection, and Certificate Verification"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routes
app.include_router(api_router)


@app.get("/")
def root():
    return {
        "name": "QBF Intelligence Platform",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }
# Solvers registered: baseline, depqbf, cadet, caqe
