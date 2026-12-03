"""
QBF Intelligence Platform — AI API Routes
Exposes endpoints for Groq & OpenAI (ChatGPT) solver explanations, workflow breakdowns,
and API key validation.
"""
from __future__ import annotations
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.models import User
from app.services.ai_service import (
    generate_solver_explanation,
    generate_workflow_explanation,
    test_api_key,
    SOLVER_KNOWLEDGE_BASE,
)

router = APIRouter(prefix="/api/ai", tags=["ai"])


class SolverExplainRequest(BaseModel):
    solver_name: str
    provider: Optional[str] = "groq"
    api_key: Optional[str] = None
    model: Optional[str] = None
    custom_question: Optional[str] = None


class WorkflowExplainRequest(BaseModel):
    qdimacs: str
    result: str
    solver_name: str
    final_decision: Optional[str] = None
    provider: Optional[str] = "groq"
    api_key: Optional[str] = None
    model: Optional[str] = None
    custom_question: Optional[str] = None


class TestKeyRequest(BaseModel):
    provider: str = Field(..., pattern="^(groq|openai)$")
    api_key: str = Field(..., min_length=10)
    model: Optional[str] = None


@router.post("/test-key")
def test_key_endpoint(
    body: TestKeyRequest,
    current_user: User = Depends(get_current_user),
):
    """Verifies that an OpenAI or Groq API key is valid."""
    result = test_api_key(
        provider=body.provider,
        api_key=body.api_key,
        model=body.model,
    )
    if not result.get("valid"):
        raise HTTPException(status_code=400, detail=result.get("error", "API key verification failed"))
    return result


@router.get("/solvers/{name}/mechanics")
def get_solver_mechanics(
    name: str,
    current_user: User = Depends(get_current_user),
):
    """Returns the comprehensive built-in mechanics for a solver without requiring LLM keys."""
    return generate_solver_explanation(solver_name=name)


@router.post("/solver-explain")
def explain_solver(
    body: SolverExplainRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Generates an in-depth explanation of how a solver works using
    OpenAI (ChatGPT) or Groq, falling back gracefully to built-in knowledge.
    """
    return generate_solver_explanation(
        solver_name=body.solver_name,
        provider=body.provider,
        api_key=body.api_key,
        model=body.model,
        custom_question=body.custom_question,
    )


@router.post("/workflow-explain")
def explain_workflow(
    body: WorkflowExplainRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Generates an AI-driven mathematical explanation of the solved QBF workflow
    using OpenAI (ChatGPT) or Groq.
    """
    return generate_workflow_explanation(
        qdimacs=body.qdimacs,
        result=body.result,
        solver_name=body.solver_name,
        final_decision=body.final_decision,
        provider=body.provider,
        api_key=body.api_key,
        model=body.model,
        custom_question=body.custom_question,
    )

