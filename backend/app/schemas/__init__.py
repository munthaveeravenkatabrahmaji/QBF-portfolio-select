"""
QBF Intelligence Platform — Pydantic Schemas
"""
from __future__ import annotations
from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.models import (
    DifficultyLevel, SolverResult, FinalDecision, CertificateStatus,
    InputType, ExecutionStepStatus, SolverAvailability
)


# ─────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────

class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    is_active: bool
    is_admin: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ─────────────────────────────────────────────
# Problem
# ─────────────────────────────────────────────

class ProblemCreate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    input_type: InputType
    raw_input: str = Field(..., min_length=1)


class ProblemOut(BaseModel):
    id: int
    user_id: int
    title: Optional[str]
    description: Optional[str]
    input_type: InputType
    raw_input: str
    conversion_success: Optional[bool]
    conversion_notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# QBF
# ─────────────────────────────────────────────

class QDIMACSParseRequest(BaseModel):
    qdimacs: str = Field(..., min_length=1)


class QBFValidateRequest(BaseModel):
    qdimacs: str


class QBFAnalyzeRequest(BaseModel):
    qdimacs: str


class QBFGenerateRequest(BaseModel):
    input_type: InputType
    raw_input: str


class QBFGenerateResponse(BaseModel):
    success: bool
    qdimacs: Optional[str] = None
    error: Optional[str] = None
    notes: Optional[str] = None


class QBFFeaturesOut(BaseModel):
    id: int
    qbf_instance_id: int
    num_variables: Optional[int]
    num_clauses: Optional[int]
    num_universal: Optional[int]
    num_existential: Optional[int]
    num_quantifier_blocks: Optional[int]
    num_quantifier_alternations: Optional[int]
    clause_variable_ratio: Optional[float]
    avg_clause_length: Optional[float]
    min_clause_length: Optional[int]
    max_clause_length: Optional[int]
    positive_literals: Optional[int]
    negative_literals: Optional[int]
    max_variable_occurrences: Optional[int]
    min_variable_occurrences: Optional[int]
    avg_variable_occurrences: Optional[float]
    universal_ratio: Optional[float]
    prefix_structure: Optional[List[Dict[str, Any]]]
    formula_depth: Optional[int]
    extracted_at: datetime
    extractor_version: str

    model_config = {"from_attributes": True}


class QBFInstanceOut(BaseModel):
    id: int
    qdimacs_hash: str
    num_variables: Optional[int]
    num_clauses: Optional[int]
    is_valid: Optional[bool]
    validation_errors: Optional[List[str]]
    source: str
    created_at: datetime
    features: Optional[QBFFeaturesOut] = None

    model_config = {"from_attributes": True}


class ParseValidateResponse(BaseModel):
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    num_variables: Optional[int] = None
    num_clauses: Optional[int] = None
    prefix_structure: Optional[List[Dict[str, Any]]] = None


# ─────────────────────────────────────────────
# Difficulty
# ─────────────────────────────────────────────

class DifficultyPredictRequest(BaseModel):
    qbf_instance_id: Optional[int] = None
    qdimacs: Optional[str] = None


class DifficultyPredictResponse(BaseModel):
    difficulty: DifficultyLevel
    confidence: Optional[float]
    method: str
    explanation: Optional[List[Dict[str, Any]]]
    feature_vector: Optional[Dict[str, Any]]


class DifficultyPredictionOut(BaseModel):
    id: int
    qbf_instance_id: int
    difficulty: DifficultyLevel
    confidence: Optional[float]
    method: str
    explanation: Optional[List[Dict[str, Any]]]
    predicted_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Solver
# ─────────────────────────────────────────────

class SolverOut(BaseModel):
    id: int
    name: str
    display_name: str
    version: Optional[str]
    executable_path: Optional[str]
    availability: SolverAvailability
    supports_certificates: bool
    description: Optional[str]
    website: Optional[str]
    last_checked_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Portfolio
# ─────────────────────────────────────────────

class PortfolioSelectRequest(BaseModel):
    qbf_instance_id: int


class PortfolioDecisionOut(BaseModel):
    id: int
    qbf_instance_id: int
    selected_solver_id: int
    selected_solver: Optional[SolverOut] = None
    difficulty: Optional[DifficultyLevel]
    selection_method: str
    selection_reason: Optional[str]
    candidate_solvers: Optional[List[Dict[str, Any]]]
    decided_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Solve
# ─────────────────────────────────────────────

class SolveRequest(BaseModel):
    problem_id: Optional[int] = None
    qbf_instance_id: Optional[int] = None
    qdimacs: Optional[str] = None
    input_type: Optional[InputType] = InputType.QDIMACS
    raw_input: Optional[str] = None
    solver_name: Optional[str] = None  # override portfolio selection


class ExecutionStepOut(BaseModel):
    id: int
    step_name: str
    status: ExecutionStepStatus
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[float]
    metadata: Optional[Dict[str, Any]] = Field(default=None, alias="meta_data")
    error_message: Optional[str]

    model_config = {"from_attributes": True, "populate_by_name": True}


class CertificateOut(BaseModel):
    id: int
    certificate_id: str
    solver_name: str
    certificate_type: Optional[str]
    status: CertificateStatus
    sha256_hash: Optional[str]
    size_bytes: Optional[int]
    generated_at: datetime

    model_config = {"from_attributes": True}


class SolverRunOut(BaseModel):
    id: int
    execution_id: str
    qbf_instance_id: int
    solver_name: Optional[str] = None
    result: Optional[SolverResult]
    final_decision: Optional[FinalDecision]
    runtime_ms: Optional[float]
    memory_mb: Optional[float]
    solver_stdout: Optional[str] = None
    solver_stderr: Optional[str] = None
    exit_code: Optional[int] = None
    timed_out: bool
    error_message: Optional[str]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    created_at: datetime
    certificate: Optional[CertificateOut] = None
    execution_steps: Optional[List[ExecutionStepOut]] = []

    model_config = {"from_attributes": True}


class SolveResponse(BaseModel):
    execution_id: str
    status: str  # PENDING, RUNNING, COMPLETED, ERROR
    qbf_instance: Optional[QBFInstanceOut] = None
    features: Optional[QBFFeaturesOut] = None
    difficulty: Optional[DifficultyPredictionOut] = None
    portfolio_decision: Optional[PortfolioDecisionOut] = None
    solver_run: Optional[SolverRunOut] = None
    final_decision: Optional[FinalDecision] = None
    message: Optional[str] = None
    solution_walkthrough: Optional[Dict[str, Any]] = None


# ─────────────────────────────────────────────
# Analytics
# ─────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_problems: int
    total_qbf_instances: int
    total_solved: int
    total_true: int
    total_false: int
    total_unknown: int
    total_error: int
    total_timeout: int
    verified_certificates: int
    unverified_certificates: int
    missing_certificates: int
    avg_runtime_ms: Optional[float]
    median_runtime_ms: Optional[float]
    p95_runtime_ms: Optional[float]
    difficulty_distribution: Dict[str, int]
    solver_usage: Dict[str, int]
    recent_runs: List[Dict[str, Any]]


# ─────────────────────────────────────────────
# Health
# ─────────────────────────────────────────────

class ComponentStatus(BaseModel):
    name: str
    status: str
    version: Optional[str] = None
    message: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    components: List[ComponentStatus]
    timestamp: datetime
