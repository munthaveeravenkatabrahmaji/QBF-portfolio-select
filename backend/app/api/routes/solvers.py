"""
QBF Intelligence Platform — Solvers Route
GET /api/solvers
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))

from fastapi import APIRouter, Depends
from app.core.security import get_current_user
from app.models import User
from solvers.registry import solver_registry

router = APIRouter(prefix="/api/solvers", tags=["solvers"])


@router.get("")
def list_solvers(current_user: User = Depends(get_current_user)):
    """Returns actual solver status — never fakes availability."""
    return solver_registry.status_summary()


@router.get("/{name}/test")
def test_solver(name: str, current_user: User = Depends(get_current_user)):
    """Test a solver with a trivially true QBF."""
    adapter = solver_registry.get(name)
    if not adapter:
        return {"name": name, "status": "NOT_FOUND", "error": "Solver not registered"}

    if not adapter.is_available():
        return {
            "name": name,
            "status": adapter.get_status().value,
            "error": "Solver is not installed or available"
        }

    test_qdimacs = "c Test QBF\np cnf 2 1\ne 1 2 0\n1 2 0\n"
    output = adapter.solve(test_qdimacs, timeout=10)
    return {
        "name": name,
        "display_name": adapter.get_display_name(),
        "version": adapter.get_version(),
        "status": adapter.get_status().value,
        "test_result": output.result.value,
        "runtime_ms": output.runtime_ms,
        "stdout": output.stdout[:500] if output.stdout else None,
        "error": output.error_message,
    }
