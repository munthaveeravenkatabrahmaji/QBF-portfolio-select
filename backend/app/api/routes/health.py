"""
QBF Intelligence Platform — Health Route
GET /api/health
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.core.database import get_db
from app.schemas import HealthResponse, ComponentStatus
from solvers.registry import solver_registry

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    components = []

    # Backend
    components.append(ComponentStatus(name="Backend", status="ONLINE", version="1.0.0"))

    # Database
    try:
        db.execute(__import__('sqlalchemy').text("SELECT 1"))
        components.append(ComponentStatus(name="Database (PostgreSQL)", status="ONLINE"))
    except Exception as e:
        components.append(ComponentStatus(name="Database (PostgreSQL)", status="OFFLINE", message=str(e)))

    # Redis (optional)
    try:
        from app.core.config import settings
        if settings.REDIS_URL:
            import redis
            r = redis.from_url(settings.REDIS_URL)
            r.ping()
            components.append(ComponentStatus(name="Redis", status="ONLINE"))
        else:
            components.append(ComponentStatus(name="Redis", status="NOT_CONFIGURED"))
    except Exception as e:
        components.append(ComponentStatus(name="Redis", status="OFFLINE", message=str(e)))

    # Solvers
    for info in solver_registry.status_summary():
        components.append(ComponentStatus(
            name=info["display_name"],
            status=info["status"],
            version=info.get("version"),
        ))

    overall = "ONLINE" if all(
        c.status in ("ONLINE", "NOT_CONFIGURED", "AVAILABLE")
        or c.name.startswith("DepQBF") or c.name.startswith("CAQE") or c.name.startswith("CADET")
        for c in components
    ) else "DEGRADED"

    return HealthResponse(
        status=overall,
        components=components,
        timestamp=datetime.now(timezone.utc),
    )
