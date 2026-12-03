"""
QBF Intelligence Platform — History Route
GET /api/history
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, SolverRun, QBFInstance, Solver, SolverResult, FinalDecision, DifficultyLevel
from app.schemas import SolverRunOut

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
    result: Optional[str] = None,
    final_decision: Optional[str] = None,
    difficulty: Optional[str] = None,
    solver: Optional[str] = None,
    search: Optional[str] = None,
):
    query = db.query(SolverRun)

    if result:
        try:
            query = query.filter(SolverRun.result == SolverResult(result))
        except ValueError:
            pass

    if final_decision:
        try:
            query = query.filter(SolverRun.final_decision == FinalDecision(final_decision))
        except ValueError:
            pass

    if solver:
        query = query.join(Solver, SolverRun.solver_id == Solver.id).filter(
            Solver.name == solver
        )

    if search:
        query = query.filter(SolverRun.execution_id.contains(search))

    total = query.count()
    runs = query.order_by(SolverRun.created_at.desc()).offset(skip).limit(limit).all()

    items = []
    for run in runs:
        sol = db.query(Solver).filter(Solver.id == run.solver_id).first()
        qbf = db.query(QBFInstance).filter(QBFInstance.id == run.qbf_instance_id).first()
        items.append({
            "execution_id": run.execution_id,
            "result": run.result.value if run.result else None,
            "final_decision": run.final_decision.value if run.final_decision else None,
            "solver": sol.display_name if sol else "Unknown",
            "runtime_ms": run.runtime_ms,
            "timed_out": run.timed_out,
            "num_variables": qbf.num_variables if qbf else None,
            "num_clauses": qbf.num_clauses if qbf else None,
            "created_at": run.created_at.isoformat() if run.created_at else None,
        })

    return {"total": total, "items": items, "skip": skip, "limit": limit}
