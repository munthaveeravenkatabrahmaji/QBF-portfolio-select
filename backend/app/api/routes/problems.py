"""
QBF Intelligence Platform — Problems Route
POST /api/problems
GET  /api/problems
GET  /api/problems/{id}
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, Problem
from app.schemas import ProblemCreate, ProblemOut

router = APIRouter(prefix="/api/problems", tags=["problems"])


@router.post("", response_model=ProblemOut, status_code=201)
def create_problem(
    body: ProblemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    problem = Problem(
        user_id=current_user.id,
        title=body.title,
        description=body.description,
        input_type=body.input_type,
        raw_input=body.raw_input,
    )
    db.add(problem)
    db.commit()
    db.refresh(problem)
    return ProblemOut.model_validate(problem)


@router.get("", response_model=List[ProblemOut])
def list_problems(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    problems = db.query(Problem).filter(
        Problem.user_id == current_user.id
    ).order_by(Problem.created_at.desc()).offset(skip).limit(limit).all()
    return [ProblemOut.model_validate(p) for p in problems]


@router.get("/{problem_id}", response_model=ProblemOut)
def get_problem(
    problem_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    problem = db.query(Problem).filter(
        Problem.id == problem_id,
        Problem.user_id == current_user.id
    ).first()
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    return ProblemOut.model_validate(problem)
