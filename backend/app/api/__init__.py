"""
QBF Intelligence Platform — API Router
"""
from fastapi import APIRouter
from app.api.routes import auth, qbf, solve, analytics, solvers, problems, history, health, ai

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(qbf.router)
api_router.include_router(solve.router)
api_router.include_router(analytics.router)
api_router.include_router(solvers.router)
api_router.include_router(problems.router)
api_router.include_router(history.router)
api_router.include_router(health.router)
api_router.include_router(ai.router)
