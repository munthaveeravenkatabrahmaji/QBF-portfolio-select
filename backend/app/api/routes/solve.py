"""
QBF Intelligence Platform — Solve Routes
POST /api/solve
GET  /api/solve/{execution_id}
GET  /api/solve/{execution_id}/status
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, SolverRun, QBFInstance, QBFFeatures, DifficultyPrediction, PortfolioDecision
from app.schemas import SolveRequest, SolveResponse, SolverRunOut, QBFInstanceOut, QBFFeaturesOut, DifficultyPredictionOut, PortfolioDecisionOut
from app.services.solve_service import SolveService
from qbf_engine.input_converter import auto_convert, NaturalLanguageConverter, NumericalConverter, StructuredQBFConverter
from qbf_engine.explainer import QBFSolutionExplainer
from app.models import InputType

router = APIRouter(prefix="/api/solve", tags=["solve"])
nl_conv = NaturalLanguageConverter()
num_conv = NumericalConverter()
struct_conv = StructuredQBFConverter()


@router.post("", response_model=SolveResponse)
def solve(
    body: SolveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Determine QDIMACS to use (supports any manually typed question, formula, or QDIMACS)
    qdimacs = None
    input_text = (body.qdimacs or body.raw_input or "").strip()

    if body.input_type == InputType.EXAMPLE and not input_text:
        qdimacs = (
            "c Example QBF\np cnf 2 2\na 1 0\ne 2 0\n1 2 0\n-1 -2 0\n"
        )
    elif input_text:
        # Check if already pure QDIMACS format
        if ("\np cnf" in input_text or input_text.startswith("p cnf")) and (" 0" in input_text):
            qdimacs = input_text if input_text.endswith("\n") else input_text + "\n"
        else:
            # Auto-understand manually typed questions, boolean formulas, or numerical problems
            conv = auto_convert(input_text)
            if not conv.success:
                raise HTTPException(status_code=422, detail=conv.error)
            qdimacs = conv.qdimacs

    if not qdimacs:
        raise HTTPException(status_code=422, detail="No input provided")

    # Run the pipeline
    service = SolveService(db)
    solver_run = service.run(
        qdimacs=qdimacs,
        problem_id=body.problem_id,
        solver_override=body.solver_name,
    )

    return _build_solve_response(solver_run, db)


@router.get("/{execution_id}", response_model=SolveResponse)
def get_solve_result(
    execution_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    run = db.query(SolverRun).filter(SolverRun.execution_id == execution_id).first()
    if not run:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")
    return _build_solve_response(run, db)


@router.get("/{execution_id}/status")
def get_solve_status(
    execution_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    run = db.query(SolverRun).filter(SolverRun.execution_id == execution_id).first()
    if not run:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")
    return {
        "execution_id": execution_id,
        "result": run.result.value if run.result else None,
        "final_decision": run.final_decision.value if run.final_decision else None,
        "timed_out": run.timed_out,
        "runtime_ms": run.runtime_ms,
        "finished_at": run.finished_at,
    }


def _build_solve_response(run: SolverRun, db: Session) -> SolveResponse:
    qbf_instance = db.query(QBFInstance).filter(QBFInstance.id == run.qbf_instance_id).first()
    features = None
    difficulty = None
    portfolio = None

    if qbf_instance:
        features = db.query(QBFFeatures).filter(
            QBFFeatures.qbf_instance_id == qbf_instance.id
        ).first()
        difficulty = db.query(DifficultyPrediction).filter(
            DifficultyPrediction.qbf_instance_id == qbf_instance.id
        ).order_by(DifficultyPrediction.predicted_at.desc()).first()
        portfolio = db.query(PortfolioDecision).filter(
            PortfolioDecision.id == run.portfolio_decision_id
        ).first()

    # Build SolverRunOut and attach solver_name
    solver_out = SolverRunOut.model_validate(run)
    solver_name = run.solver.name if run.solver else "solver"
    solver_out.solver_name = solver_name

    # Build solution walkthrough / worked example
    walkthrough = None
    if qbf_instance and run.result:
        try:
            explainer = QBFSolutionExplainer()
            walkthrough = explainer.explain(
                qdimacs=qbf_instance.qdimacs_text,
                result=run.result.value if run.result else "UNKNOWN",
                solver_name=solver_name,
                solver_stdout=run.solver_stdout,
                features=features,
            )
        except Exception:
            walkthrough = None

    return SolveResponse(
        execution_id=run.execution_id,
        status="COMPLETED" if run.finished_at else "RUNNING",
        qbf_instance=QBFInstanceOut.model_validate(qbf_instance) if qbf_instance else None,
        features=QBFFeaturesOut.model_validate(features) if features else None,
        difficulty=DifficultyPredictionOut.model_validate(difficulty) if difficulty else None,
        portfolio_decision=PortfolioDecisionOut.model_validate(portfolio) if portfolio else None,
        solver_run=solver_out,
        final_decision=run.final_decision,
        solution_walkthrough=walkthrough,
    )
