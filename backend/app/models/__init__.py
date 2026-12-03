"""
QBF Intelligence Platform — All SQLAlchemy Models
"""
from __future__ import annotations
import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Float, DateTime,
    ForeignKey, Enum, JSON, BigInteger, Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum


def utcnow():
    return datetime.now(timezone.utc)


# ─────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────

class DifficultyLevel(str, enum.Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"
    UNKNOWN = "UNKNOWN"


class SolverResult(str, enum.Enum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNKNOWN = "UNKNOWN"
    ERROR = "ERROR"
    TIMEOUT = "TIMEOUT"


class FinalDecision(str, enum.Enum):
    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    UNVERIFIED = "UNVERIFIED"
    UNKNOWN = "UNKNOWN"
    ERROR = "ERROR"


class CertificateStatus(str, enum.Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    MISSING = "MISSING"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    ERROR = "ERROR"


class InputType(str, enum.Enum):
    QDIMACS = "QDIMACS"
    STRUCTURED = "STRUCTURED"
    NATURAL_LANGUAGE = "NATURAL_LANGUAGE"
    NUMERICAL = "NUMERICAL"
    EXAMPLE = "EXAMPLE"


class ExecutionStepStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class SolverAvailability(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    NOT_INSTALLED = "NOT_INSTALLED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    ERROR = "ERROR"


# ─────────────────────────────────────────────
# User
# ─────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    problems = relationship("Problem", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")


# ─────────────────────────────────────────────
# Problem (user-submitted problem)
# ─────────────────────────────────────────────

class Problem(Base):
    __tablename__ = "problems"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(512), nullable=True)
    description = Column(Text, nullable=True)
    input_type = Column(Enum(InputType), nullable=False)
    raw_input = Column(Text, nullable=False)
    normalized_input = Column(Text, nullable=True)
    conversion_notes = Column(Text, nullable=True)
    conversion_success = Column(Boolean, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="problems")
    qbf_instances = relationship("QBFInstance", back_populates="problem")


# ─────────────────────────────────────────────
# QBF Instance
# ─────────────────────────────────────────────

class QBFInstance(Base):
    __tablename__ = "qbf_instances"

    id = Column(Integer, primary_key=True, index=True)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=True, index=True)
    qdimacs_text = Column(Text, nullable=False)
    qdimacs_hash = Column(String(64), nullable=False, index=True)
    num_variables = Column(Integer, nullable=True)
    num_clauses = Column(Integer, nullable=True)
    is_valid = Column(Boolean, nullable=True)
    validation_errors = Column(JSON, nullable=True)
    source = Column(String(64), default="user", nullable=False)  # user, benchmark, example
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    problem = relationship("Problem", back_populates="qbf_instances")
    features = relationship("QBFFeatures", back_populates="qbf_instance", uselist=False)
    solver_runs = relationship("SolverRun", back_populates="qbf_instance")
    difficulty_predictions = relationship("DifficultyPrediction", back_populates="qbf_instance")
    portfolio_decisions = relationship("PortfolioDecision", back_populates="qbf_instance")


# ─────────────────────────────────────────────
# QBF Features
# ─────────────────────────────────────────────

class QBFFeatures(Base):
    __tablename__ = "qbf_features"

    id = Column(Integer, primary_key=True, index=True)
    qbf_instance_id = Column(Integer, ForeignKey("qbf_instances.id"), nullable=False, unique=True, index=True)
    num_variables = Column(Integer, nullable=True)
    num_clauses = Column(Integer, nullable=True)
    num_universal = Column(Integer, nullable=True)
    num_existential = Column(Integer, nullable=True)
    num_quantifier_blocks = Column(Integer, nullable=True)
    num_quantifier_alternations = Column(Integer, nullable=True)
    clause_variable_ratio = Column(Float, nullable=True)
    avg_clause_length = Column(Float, nullable=True)
    min_clause_length = Column(Integer, nullable=True)
    max_clause_length = Column(Integer, nullable=True)
    positive_literals = Column(Integer, nullable=True)
    negative_literals = Column(Integer, nullable=True)
    max_variable_occurrences = Column(Integer, nullable=True)
    min_variable_occurrences = Column(Integer, nullable=True)
    avg_variable_occurrences = Column(Float, nullable=True)
    universal_ratio = Column(Float, nullable=True)
    prefix_structure = Column(JSON, nullable=True)   # list of {quantifier, count}
    formula_depth = Column(Integer, nullable=True)
    extracted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    extractor_version = Column(String(32), default="1.0.0", nullable=False)

    qbf_instance = relationship("QBFInstance", back_populates="features")


# ─────────────────────────────────────────────
# Difficulty Prediction
# ─────────────────────────────────────────────

class DifficultyPrediction(Base):
    __tablename__ = "difficulty_predictions"

    id = Column(Integer, primary_key=True, index=True)
    qbf_instance_id = Column(Integer, ForeignKey("qbf_instances.id"), nullable=False, index=True)
    ml_model_id = Column(Integer, ForeignKey("ml_models.id"), nullable=True)
    difficulty = Column(Enum(DifficultyLevel), nullable=False)
    confidence = Column(Float, nullable=True)
    method = Column(String(64), nullable=False, default="rule_based")  # rule_based, decision_tree, random_forest
    feature_vector = Column(JSON, nullable=True)
    explanation = Column(JSON, nullable=True)
    predicted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    qbf_instance = relationship("QBFInstance", back_populates="difficulty_predictions")
    ml_model = relationship("MLModel", back_populates="predictions")


# ─────────────────────────────────────────────
# Solver
# ─────────────────────────────────────────────

class Solver(Base):
    __tablename__ = "solvers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False, index=True)
    display_name = Column(String(128), nullable=False)
    version = Column(String(64), nullable=True)
    executable_path = Column(String(512), nullable=True)
    availability = Column(Enum(SolverAvailability), nullable=False, default=SolverAvailability.NOT_INSTALLED)
    supports_certificates = Column(Boolean, default=False, nullable=False)
    description = Column(Text, nullable=True)
    website = Column(String(512), nullable=True)
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    solver_runs = relationship("SolverRun", back_populates="solver")
    portfolio_decisions = relationship("PortfolioDecision", back_populates="selected_solver")


# ─────────────────────────────────────────────
# Portfolio Decision
# ─────────────────────────────────────────────

class PortfolioDecision(Base):
    __tablename__ = "portfolio_decisions"

    id = Column(Integer, primary_key=True, index=True)
    qbf_instance_id = Column(Integer, ForeignKey("qbf_instances.id"), nullable=False, index=True)
    selected_solver_id = Column(Integer, ForeignKey("solvers.id"), nullable=False)
    difficulty = Column(Enum(DifficultyLevel), nullable=True)
    selection_method = Column(String(64), nullable=False, default="rule_based")
    selection_reason = Column(Text, nullable=True)
    candidate_solvers = Column(JSON, nullable=True)  # [{name, reason, score}]
    model_version = Column(String(64), nullable=True)
    decided_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    qbf_instance = relationship("QBFInstance", back_populates="portfolio_decisions")
    selected_solver = relationship("Solver", back_populates="portfolio_decisions")


# ─────────────────────────────────────────────
# Solver Run (single execution of a solver)
# ─────────────────────────────────────────────

class SolverRun(Base):
    __tablename__ = "solver_runs"

    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(String(36), unique=True, nullable=False, index=True, default=lambda: str(uuid.uuid4()))
    qbf_instance_id = Column(Integer, ForeignKey("qbf_instances.id"), nullable=False, index=True)
    solver_id = Column(Integer, ForeignKey("solvers.id"), nullable=False)
    portfolio_decision_id = Column(Integer, ForeignKey("portfolio_decisions.id"), nullable=True)
    result = Column(Enum(SolverResult), nullable=True)
    final_decision = Column(Enum(FinalDecision), nullable=True)
    runtime_ms = Column(Float, nullable=True)
    memory_mb = Column(Float, nullable=True)
    solver_stdout = Column(Text, nullable=True)
    solver_stderr = Column(Text, nullable=True)
    exit_code = Column(Integer, nullable=True)
    timed_out = Column(Boolean, default=False, nullable=False)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    qbf_instance = relationship("QBFInstance", back_populates="solver_runs")
    solver = relationship("Solver", back_populates="solver_runs")
    certificate = relationship("Certificate", back_populates="solver_run", uselist=False)
    execution_steps = relationship("ExecutionStep", back_populates="solver_run")


# ─────────────────────────────────────────────
# Certificate
# ─────────────────────────────────────────────

class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    certificate_id = Column(String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    solver_run_id = Column(Integer, ForeignKey("solver_runs.id"), nullable=False, index=True)
    qbf_instance_id = Column(Integer, ForeignKey("qbf_instances.id"), nullable=False, index=True)
    solver_name = Column(String(64), nullable=False)
    certificate_type = Column(String(64), nullable=True)  # skolem, herbrand, aig, trace, assignment
    status = Column(Enum(CertificateStatus), nullable=False, default=CertificateStatus.MISSING)
    file_path = Column(String(1024), nullable=True)
    sha256_hash = Column(String(64), nullable=True)
    size_bytes = Column(BigInteger, nullable=True)
    content = Column(Text, nullable=True)     # small certificates stored inline
    meta_data = Column("metadata", JSON, nullable=True)
    generated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    solver_run = relationship("SolverRun", back_populates="certificate")
    verifications = relationship("CertificateVerification", back_populates="certificate")


# ─────────────────────────────────────────────
# Certificate Verification
# ─────────────────────────────────────────────

class CertificateVerification(Base):
    __tablename__ = "certificate_verifications"

    id = Column(Integer, primary_key=True, index=True)
    certificate_id = Column(Integer, ForeignKey("certificates.id"), nullable=False, index=True)
    checker_name = Column(String(128), nullable=False)
    checker_version = Column(String(64), nullable=True)
    verification_result = Column(Enum(CertificateStatus), nullable=False)
    verification_runtime_ms = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    verified_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    certificate = relationship("Certificate", back_populates="verifications")


# ─────────────────────────────────────────────
# Execution Steps
# ─────────────────────────────────────────────

class ExecutionStep(Base):
    __tablename__ = "execution_steps"

    id = Column(Integer, primary_key=True, index=True)
    solver_run_id = Column(Integer, ForeignKey("solver_runs.id"), nullable=False, index=True)
    step_name = Column(String(64), nullable=False)
    status = Column(Enum(ExecutionStepStatus), nullable=False, default=ExecutionStepStatus.PENDING)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Float, nullable=True)
    meta_data = Column("metadata", JSON, nullable=True)
    error_message = Column(Text, nullable=True)

    solver_run = relationship("SolverRun", back_populates="execution_steps")


# ─────────────────────────────────────────────
# ML Models
# ─────────────────────────────────────────────

class MLModel(Base):
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    version = Column(String(64), nullable=False)
    model_type = Column(String(64), nullable=False)  # decision_tree, random_forest, rule_based
    task = Column(String(64), nullable=False)         # difficulty_prediction, solver_selection
    file_path = Column(String(1024), nullable=True)
    accuracy = Column(Float, nullable=True)
    precision_score = Column(Float, nullable=True)
    recall_score = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    training_samples = Column(Integer, nullable=True)
    feature_names = Column(JSON, nullable=True)
    hyperparameters = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=False, nullable=False)
    trained_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    predictions = relationship("DifficultyPrediction", back_populates="ml_model")


# ─────────────────────────────────────────────
# Benchmark Datasets
# ─────────────────────────────────────────────

class BenchmarkDataset(Base):
    __tablename__ = "benchmark_datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(256), nullable=False)
    description = Column(Text, nullable=True)
    source = Column(String(256), nullable=True)  # QBFEVAL, QBFLIB, user
    version = Column(String(64), nullable=True)
    total_instances = Column(Integer, default=0, nullable=False)
    file_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    instances = relationship("BenchmarkInstance", back_populates="dataset")


class BenchmarkInstance(Base):
    __tablename__ = "benchmark_instances"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("benchmark_datasets.id"), nullable=False, index=True)
    qbf_instance_id = Column(Integer, ForeignKey("qbf_instances.id"), nullable=False, index=True)
    instance_name = Column(String(512), nullable=True)
    known_result = Column(Enum(SolverResult), nullable=True)

    dataset = relationship("BenchmarkDataset", back_populates="instances")
    runs = relationship("BenchmarkRun", back_populates="instance")


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id = Column(Integer, primary_key=True, index=True)
    instance_id = Column(Integer, ForeignKey("benchmark_instances.id"), nullable=False, index=True)
    solver_run_id = Column(Integer, ForeignKey("solver_runs.id"), nullable=False)
    run_config = Column(JSON, nullable=True)
    random_seed = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    instance = relationship("BenchmarkInstance", back_populates="runs")


# ─────────────────────────────────────────────
# Audit Log
# ─────────────────────────────────────────────

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(128), nullable=False)
    resource_type = Column(String(64), nullable=True)
    resource_id = Column(String(64), nullable=True)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(512), nullable=True)
    meta_data = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="audit_logs")
