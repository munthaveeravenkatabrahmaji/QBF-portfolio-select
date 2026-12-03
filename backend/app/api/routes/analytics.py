"""
QBF Intelligence Platform — Analytics Routes
GET /api/analytics/dashboard
GET /api/analytics/solvers
GET /api/analytics/runtime
GET /api/analytics/difficulty
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import (
    User, SolverRun, QBFInstance, DifficultyPrediction, Certificate,
    Solver, SolverResult, CertificateStatus, DifficultyLevel, FinalDecision
)
import statistics

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/dashboard")
def dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_problems = db.query(QBFInstance).count()
    total_runs = db.query(SolverRun).count()

    result_counts = db.query(
        SolverRun.result, func.count(SolverRun.id)
    ).group_by(SolverRun.result).all()
    result_map = {r.value if r else "NONE": c for r, c in result_counts}

    cert_counts = db.query(
        Certificate.status, func.count(Certificate.id)
    ).group_by(Certificate.status).all()
    cert_map = {s.value if s else "NONE": c for s, c in cert_counts}

    diff_counts = db.query(
        DifficultyPrediction.difficulty, func.count(DifficultyPrediction.id)
    ).group_by(DifficultyPrediction.difficulty).all()
    diff_map = {d.value if d else "NONE": c for d, c in diff_counts}

    solver_counts = db.query(
        Solver.name, func.count(SolverRun.id)
    ).join(SolverRun, SolverRun.solver_id == Solver.id).group_by(Solver.name).all()
    solver_map = {name: count for name, count in solver_counts}

    # Runtime stats
    runtimes = db.query(SolverRun.runtime_ms).filter(
        SolverRun.runtime_ms.isnot(None)
    ).all()
    runtime_values = [r[0] for r in runtimes if r[0]]
    avg_runtime = round(statistics.mean(runtime_values), 2) if runtime_values else None
    median_runtime = round(statistics.median(runtime_values), 2) if runtime_values else None
    p95_runtime = None
    if runtime_values:
        sorted_rt = sorted(runtime_values)
        p95_idx = int(0.95 * len(sorted_rt))
        p95_runtime = round(sorted_rt[p95_idx], 2)

    # Recent runs
    recent = db.query(SolverRun).order_by(SolverRun.created_at.desc()).limit(10).all()
    recent_runs = [
        {
            "execution_id": r.execution_id,
            "result": r.result.value if r.result else None,
            "final_decision": r.final_decision.value if r.final_decision else None,
            "runtime_ms": r.runtime_ms,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in recent
    ]

    return {
        "total_problems": total_problems,
        "total_qbf_instances": total_problems,
        "total_solved": total_runs,
        "total_true": result_map.get("TRUE", 0),
        "total_false": result_map.get("FALSE", 0),
        "total_unknown": result_map.get("UNKNOWN", 0),
        "total_error": result_map.get("ERROR", 0),
        "total_timeout": result_map.get("TIMEOUT", 0),
        "verified_certificates": cert_map.get("VALID", 0),
        "unverified_certificates": cert_map.get("MISSING", 0),
        "missing_certificates": cert_map.get("NOT_SUPPORTED", 0),
        "avg_runtime_ms": avg_runtime,
        "median_runtime_ms": median_runtime,
        "p95_runtime_ms": p95_runtime,
        "difficulty_distribution": diff_map,
        "solver_usage": solver_map,
        "recent_runs": recent_runs,
    }


@router.get("/solvers")
def solver_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    solvers = db.query(Solver).all()
    result = []
    for s in solvers:
        runs = db.query(SolverRun).filter(SolverRun.solver_id == s.id).all()
        total = len(runs)
        true_count = sum(1 for r in runs if r.result == SolverResult.TRUE)
        false_count = sum(1 for r in runs if r.result == SolverResult.FALSE)
        unknown_count = sum(1 for r in runs if r.result == SolverResult.UNKNOWN)
        timeout_count = sum(1 for r in runs if r.timed_out)
        runtimes = [r.runtime_ms for r in runs if r.runtime_ms]
        avg_rt = round(statistics.mean(runtimes), 2) if runtimes else None
        result.append({
            "name": s.name,
            "display_name": s.display_name,
            "availability": s.availability.value,
            "total_runs": total,
            "true": true_count,
            "false": false_count,
            "unknown": unknown_count,
            "timeout": timeout_count,
            "avg_runtime_ms": avg_rt,
        })
    return result


@router.get("/runtime")
def runtime_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    runs = db.query(SolverRun).filter(SolverRun.runtime_ms.isnot(None)).all()
    if not runs:
        return {"message": "Insufficient data"}
    buckets = {"0-100ms": 0, "100-1000ms": 0, "1-10s": 0, "10s+": 0}
    for r in runs:
        ms = r.runtime_ms
        if ms < 100:
            buckets["0-100ms"] += 1
        elif ms < 1000:
            buckets["100-1000ms"] += 1
        elif ms < 10000:
            buckets["1-10s"] += 1
        else:
            buckets["10s+"] += 1
    return {"distribution": buckets, "total": len(runs)}


@router.get("/difficulty")
def difficulty_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total = db.query(DifficultyPrediction).count()
    if total == 0:
        return {"message": "Insufficient benchmark data"}
    counts = db.query(
        DifficultyPrediction.difficulty, func.count(DifficultyPrediction.id)
    ).group_by(DifficultyPrediction.difficulty).all()
    return {
        "total": total,
        "distribution": {d.value if d else "UNKNOWN": c for d, c in counts}
    }
