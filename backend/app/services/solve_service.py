"""
QBF Intelligence Platform — Core Solve Service
Orchestrates the complete QBF workflow end-to-end.
"""
from __future__ import annotations
import hashlib
import uuid
import sys
import os
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

# Add engine and solvers to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from app.models import (
    QBFInstance, QBFFeatures, DifficultyPrediction, PortfolioDecision,
    SolverRun, ExecutionStep, Certificate, CertificateVerification, Solver,
    DifficultyLevel, SolverResult, FinalDecision, CertificateStatus,
    ExecutionStepStatus, SolverAvailability,
)
from app.core.config import settings
from qbf_engine.parser import QDIMACSParser, QDIMACSParseError
from qbf_engine.validator import QBFValidator
from qbf_engine.feature_extractor import QBFFeatureExtractor
from ml.inference.difficulty_predictor import DifficultyPredictionService
from ml.inference.portfolio_selector import PortfolioService
from solvers.registry import solver_registry
from certificates.checkers.certificate_verifier import IndependentCertificateVerifier


def sha256_of(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def utcnow():
    return datetime.now(timezone.utc)


def _add_step(db: Session, solver_run: SolverRun, name: str,
              status: ExecutionStepStatus, duration_ms: Optional[float] = None,
              metadata: Optional[dict] = None, error: Optional[str] = None):
    step = ExecutionStep(
        solver_run_id=solver_run.id,
        step_name=name,
        status=status,
        started_at=utcnow(),
        completed_at=utcnow(),
        duration_ms=duration_ms,
        meta_data=metadata,
        error_message=error,
    )
    db.add(step)
    db.flush()
    return step


class SolveService:
    """
    End-to-end solve pipeline:
    Input → Parse → Validate → Analyze → Predict Difficulty
    → Select Solver → Execute → Generate Certificate stub
    → Determine Final Decision → Store all in DB
    """

    def __init__(self, db: Session):
        self.db = db
        self.parser = QDIMACSParser()
        self.validator = QBFValidator()
        self.extractor = QBFFeatureExtractor()
        self.difficulty_service = DifficultyPredictionService(
            models_dir=settings.ML_MODELS_DIR
        )
        self.portfolio_service = PortfolioService()

    def run(
        self,
        qdimacs: str,
        problem_id: Optional[int] = None,
        solver_override: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> SolverRun:
        db = self.db
        timeout = timeout or settings.SOLVER_TIMEOUT

        # ── Create a solver run record immediately ────────────────────
        execution_id = str(uuid.uuid4())
        solver_run = SolverRun(
            execution_id=execution_id,
            qbf_instance_id=0,  # placeholder until QBF instance is created
            solver_id=0,        # placeholder
        )
        # We'll update these after QBF parsing

        # ── STEP 1: INPUT_RECEIVED ─────────────────────────────────
        t0 = utcnow()

        # ── STEP 2: QBF_PARSED ────────────────────────────────────
        t_parse_start = utcnow()
        try:
            formula = self.parser.parse(qdimacs)
        except QDIMACSParseError as e:
            # Create a minimal QBF instance for tracking
            qbf_instance = self._get_or_create_qbf_instance(qdimacs, problem_id, is_valid=False)
            solver_run.qbf_instance_id = qbf_instance.id
            solver_run.result = SolverResult.ERROR
            solver_run.final_decision = FinalDecision.ERROR
            solver_run.error_message = f"Parse error: {e}"
            solver_run.started_at = t0
            solver_run.finished_at = utcnow()
            # Get or create baseline solver record
            solver_run.solver_id = self._get_or_create_solver_record("baseline").id
            db.add(solver_run)
            db.flush()
            _add_step(db, solver_run, "QBF_PARSED", ExecutionStepStatus.FAILED,
                     error=str(e))
            db.commit()
            return solver_run

        t_parse_ms = (utcnow() - t_parse_start).total_seconds() * 1000

        # ── STEP 3: QBF_VALIDATED ─────────────────────────────────
        t_val_start = utcnow()
        validation = self.validator.validate(formula)
        t_val_ms = (utcnow() - t_val_start).total_seconds() * 1000

        # ── Create or retrieve QBF instance ────────────────────────
        qbf_instance = self._get_or_create_qbf_instance(
            qdimacs, problem_id,
            is_valid=validation.is_valid,
            validation_errors=validation.errors,
            num_variables=formula.num_variables,
            num_clauses=len(formula.clauses),
        )

        # If invalid, stop here
        if not validation.is_valid:
            solver_run.qbf_instance_id = qbf_instance.id
            solver_run.result = SolverResult.ERROR
            solver_run.final_decision = FinalDecision.ERROR
            solver_run.error_message = f"Validation failed: {'; '.join(validation.errors)}"
            solver_run.started_at = t0
            solver_run.finished_at = utcnow()
            solver_run.solver_id = self._get_or_create_solver_record("baseline").id
            db.add(solver_run)
            db.flush()
            _add_step(db, solver_run, "QBF_PARSED", ExecutionStepStatus.COMPLETED,
                     duration_ms=t_parse_ms)
            _add_step(db, solver_run, "QBF_VALIDATED", ExecutionStepStatus.FAILED,
                     duration_ms=t_val_ms,
                     error=f"Validation errors: {'; '.join(validation.errors)}")
            db.commit()
            return solver_run

        # ── STEP 4: QBF_ANALYZED ──────────────────────────────────
        t_feat_start = utcnow()
        features_vec = self.extractor.extract(formula)
        t_feat_ms = (utcnow() - t_feat_start).total_seconds() * 1000

        # Store features in DB
        db_features = self._get_or_create_features(qbf_instance.id, features_vec)

        # ── STEP 5: DIFFICULTY_PREDICTED ──────────────────────────
        t_diff_start = utcnow()
        prediction = self.difficulty_service.predict(features_vec)
        t_diff_ms = (utcnow() - t_diff_start).total_seconds() * 1000

        diff_level = DifficultyLevel(prediction.difficulty)
        db_prediction = DifficultyPrediction(
            qbf_instance_id=qbf_instance.id,
            difficulty=diff_level,
            confidence=prediction.confidence,
            method=prediction.method,
            feature_vector=prediction.feature_vector,
            explanation=prediction.explanation,
        )
        db.add(db_prediction)
        db.flush()

        # ── STEP 6: SOLVER_SELECTED ──────────────────────────────
        t_sel_start = utcnow()
        available = solver_registry.get_available()

        if solver_override:
            adapter = solver_registry.get(solver_override)
            if adapter and adapter.is_available():
                selected_name = solver_override
                selection_reason = f"Solver override: user selected '{solver_override}'"
                candidates = [{"name": solver_override, "score": 10.0, "reason": selection_reason}]
            else:
                selected_name = "baseline"
                selection_reason = f"Requested solver '{solver_override}' is not available; using baseline"
                candidates = [{"name": "baseline", "score": 1.0, "reason": selection_reason}]
        else:
            portfolio_result = self.portfolio_service.select(
                features_vec, prediction.difficulty, available, qdimacs
            )
            selected_name = portfolio_result.selected_solver_name
            selection_reason = portfolio_result.selection_reason
            candidates = portfolio_result.candidate_solvers

        t_sel_ms = (utcnow() - t_sel_start).total_seconds() * 1000
        solver_record = self._get_or_create_solver_record(selected_name)

        db_portfolio = PortfolioDecision(
            qbf_instance_id=qbf_instance.id,
            selected_solver_id=solver_record.id,
            difficulty=diff_level,
            selection_method="rule_based" if not solver_override else "manual",
            selection_reason=selection_reason,
            candidate_solvers=candidates,
        )
        db.add(db_portfolio)
        db.flush()

        # ── Finalize solver run record ────────────────────────────
        solver_run.qbf_instance_id = qbf_instance.id
        solver_run.solver_id = solver_record.id
        solver_run.portfolio_decision_id = db_portfolio.id
        solver_run.started_at = t0
        db.add(solver_run)
        db.flush()

        # Attach early steps
        _add_step(db, solver_run, "INPUT_RECEIVED", ExecutionStepStatus.COMPLETED)
        _add_step(db, solver_run, "QBF_PARSED", ExecutionStepStatus.COMPLETED, t_parse_ms)
        _add_step(db, solver_run, "QBF_VALIDATED", ExecutionStepStatus.COMPLETED, t_val_ms,
                 metadata={"warnings": validation.warnings})
        _add_step(db, solver_run, "QBF_ANALYZED", ExecutionStepStatus.COMPLETED, t_feat_ms,
                 metadata={"num_variables": features_vec.num_variables,
                           "num_clauses": features_vec.num_clauses})
        _add_step(db, solver_run, "DIFFICULTY_PREDICTED", ExecutionStepStatus.COMPLETED, t_diff_ms,
                 metadata={"difficulty": prediction.difficulty, "method": prediction.method})
        _add_step(db, solver_run, "SOLVER_SELECTED", ExecutionStepStatus.COMPLETED, t_sel_ms,
                 metadata={"selected": selected_name, "reason": selection_reason})

        # ── STEP 7: SOLVER_EXECUTED ───────────────────────────────
        adapter = solver_registry.get(selected_name)
        t_exec_start = utcnow()

        if adapter is None or not adapter.is_available():
            solver_run.result = SolverResult.ERROR
            solver_run.error_message = f"Solver '{selected_name}' not available at execution time"
            _add_step(db, solver_run, "SOLVER_EXECUTED", ExecutionStepStatus.FAILED,
                     error=solver_run.error_message)
        else:
            solver_output = adapter.solve(qdimacs, timeout=timeout)
            t_exec_ms = (utcnow() - t_exec_start).total_seconds() * 1000

            # Map SolveResult to SolverResult enum
            result_map = {
                "TRUE": SolverResult.TRUE,
                "FALSE": SolverResult.FALSE,
                "UNKNOWN": SolverResult.UNKNOWN,
                "ERROR": SolverResult.ERROR,
                "TIMEOUT": SolverResult.TIMEOUT,
            }
            solver_run.result = result_map.get(solver_output.result.value, SolverResult.ERROR)
            solver_run.runtime_ms = solver_output.runtime_ms
            solver_run.memory_mb = solver_output.memory_mb
            solver_run.solver_stdout = solver_output.stdout[:10000] if solver_output.stdout else None
            solver_run.solver_stderr = solver_output.stderr[:5000] if solver_output.stderr else None
            solver_run.exit_code = solver_output.exit_code
            solver_run.timed_out = solver_output.timed_out
            solver_run.error_message = solver_output.error_message

            _add_step(db, solver_run, "SOLVER_EXECUTED",
                     ExecutionStepStatus.COMPLETED if not solver_output.timed_out else ExecutionStepStatus.FAILED,
                     t_exec_ms,
                     metadata={"result": solver_output.result.value,
                               "exit_code": solver_output.exit_code})

        # ── STEP 8: CERTIFICATE_GENERATED ────────────────────────
        cert_verifier = IndependentCertificateVerifier()
        cert_raw = solver_output.certificate_raw if 'solver_output' in locals() else None
        cert_type = solver_output.certificate_type if 'solver_output' in locals() else None
        model_assignment = (solver_output.metadata.get("model") if 'solver_output' in locals() and solver_output.metadata else None)

        cert_data_for_hash = cert_raw or (
            f"QBF_RUN_STUB\nSolver: {selected_name}\nResult: {solver_run.result.value if solver_run.result else 'UNKNOWN'}\n"
        )
        cert_hash = hashlib.sha256(cert_data_for_hash.encode('utf-8')).hexdigest()

        # Initial determination of whether certificate evidence exists
        has_certificate_evidence = bool(cert_raw or model_assignment)
        if not has_certificate_evidence:
            cert_status = CertificateStatus.MISSING
        else:
            cert_status = CertificateStatus.MISSING  # will be updated by verifier

        cert = Certificate(
            solver_run_id=solver_run.id,
            qbf_instance_id=qbf_instance.id,
            solver_name=selected_name,
            certificate_type=cert_type or ("TRUTH_ASSIGNMENT" if model_assignment else "NONE"),
            sha256_hash=cert_hash,
            size_bytes=len(cert_data_for_hash),
            content=cert_raw if cert_raw else None,
            status=cert_status,
        )
        db.add(cert)
        db.flush()
        _add_step(
            db, solver_run, "CERTIFICATE_GENERATED",
            ExecutionStepStatus.COMPLETED if has_certificate_evidence else ExecutionStepStatus.SKIPPED,
            metadata={"has_evidence": has_certificate_evidence, "certificate_type": cert.certificate_type, "sha256": cert_hash}
        )

        # ── STEP 9: CERTIFICATE_VERIFIED ─────────────────────────
        # Independent verification execution without trusting solver result
        v_res = cert_verifier.verify_certificate(
            qdimacs_text=qdimacs,
            solver_result=solver_run.result.value if solver_run.result else "UNKNOWN",
            certificate_raw=cert_raw,
            certificate_type=cert_type,
            assignment_map=model_assignment,
        )

        # Map verification result string to CertificateStatus enum
        status_map = {
            "VALID": CertificateStatus.VALID,
            "INVALID": CertificateStatus.INVALID,
            "MISSING": CertificateStatus.MISSING,
            "NOT_SUPPORTED": CertificateStatus.NOT_SUPPORTED,
            "ERROR": CertificateStatus.ERROR,
        }
        cert.status = status_map.get(v_res.status, CertificateStatus.UNVERIFIED if hasattr(CertificateStatus, 'UNVERIFIED') else CertificateStatus.MISSING)

        cert_verification = CertificateVerification(
            certificate_id=cert.id,
            checker_name=v_res.checker_name,
            checker_version="1.0.0",
            verification_result=cert.status,
            verification_runtime_ms=v_res.verification_time_ms,
            error_message=v_res.error_message,
        )
        db.add(cert_verification)
        db.flush()

        verification_step_status = (
            ExecutionStepStatus.COMPLETED if v_res.is_valid
            else (ExecutionStepStatus.FAILED if v_res.status == "INVALID" else ExecutionStepStatus.SKIPPED)
        )
        _add_step(
            db, solver_run, "CERTIFICATE_VERIFIED",
            verification_step_status,
            duration_ms=v_res.verification_time_ms,
            metadata={"verification_status": v_res.status, "checker": v_res.checker_name, "details": v_res.details},
            error=v_res.error_message
        )

        # ── STEP 10: FINAL_DECISION ──────────────────────────────
        final_decision = self._compute_final_decision(solver_run.result, cert.status)
        solver_run.final_decision = final_decision
        solver_run.finished_at = utcnow()

        _add_step(db, solver_run, "FINAL_DECISION", ExecutionStepStatus.COMPLETED,
                 metadata={"final_decision": final_decision.value,
                           "solver_result": solver_run.result.value if solver_run.result else None,
                           "certificate_status": cert.status.value})

        db.commit()
        db.refresh(solver_run)
        return solver_run

    def _compute_final_decision(
        self,
        solver_result: Optional[SolverResult],
        cert_status: CertificateStatus,
    ) -> FinalDecision:
        """
        Decision matrix:
        TRUE/FALSE + VALID → ACCEPT
        TRUE/FALSE + INVALID → REJECT
        TRUE/FALSE + MISSING → UNVERIFIED
        TRUE/FALSE + NOT_SUPPORTED → UNVERIFIED
        UNKNOWN → UNKNOWN
        TIMEOUT → UNKNOWN
        ERROR → ERROR
        """
        if solver_result in (SolverResult.UNKNOWN, SolverResult.TIMEOUT):
            return FinalDecision.UNKNOWN
        if solver_result == SolverResult.ERROR or solver_result is None:
            return FinalDecision.ERROR
        if cert_status == CertificateStatus.VALID:
            return FinalDecision.ACCEPT
        if cert_status == CertificateStatus.INVALID:
            return FinalDecision.REJECT
        # MISSING or NOT_SUPPORTED
        return FinalDecision.UNVERIFIED

    def _get_or_create_qbf_instance(
        self, qdimacs: str, problem_id: Optional[int],
        is_valid: Optional[bool] = None,
        validation_errors: Optional[list] = None,
        num_variables: Optional[int] = None,
        num_clauses: Optional[int] = None,
    ) -> QBFInstance:
        h = sha256_of(qdimacs)
        existing = self.db.query(QBFInstance).filter(
            QBFInstance.qdimacs_hash == h
        ).first()
        if existing:
            return existing
        instance = QBFInstance(
            problem_id=problem_id,
            qdimacs_text=qdimacs,
            qdimacs_hash=h,
            num_variables=num_variables,
            num_clauses=num_clauses,
            is_valid=is_valid,
            validation_errors=validation_errors,
            source="user",
        )
        self.db.add(instance)
        self.db.flush()
        return instance

    def _get_or_create_features(
        self, qbf_instance_id: int, features_vec
    ) -> QBFFeatures:
        existing = self.db.query(QBFFeatures).filter(
            QBFFeatures.qbf_instance_id == qbf_instance_id
        ).first()
        if existing:
            return existing
        db_features = QBFFeatures(
            qbf_instance_id=qbf_instance_id,
            num_variables=features_vec.num_variables,
            num_clauses=features_vec.num_clauses,
            num_universal=features_vec.num_universal,
            num_existential=features_vec.num_existential,
            num_quantifier_blocks=features_vec.num_quantifier_blocks,
            num_quantifier_alternations=features_vec.num_quantifier_alternations,
            clause_variable_ratio=features_vec.clause_variable_ratio,
            avg_clause_length=features_vec.avg_clause_length,
            min_clause_length=features_vec.min_clause_length,
            max_clause_length=features_vec.max_clause_length,
            positive_literals=features_vec.positive_literals,
            negative_literals=features_vec.negative_literals,
            max_variable_occurrences=features_vec.max_variable_occurrences,
            min_variable_occurrences=features_vec.min_variable_occurrences,
            avg_variable_occurrences=features_vec.avg_variable_occurrences,
            universal_ratio=features_vec.universal_ratio,
            prefix_structure=features_vec.prefix_structure,
            formula_depth=features_vec.formula_depth,
            extractor_version=QBFFeatureExtractor.VERSION,
        )
        self.db.add(db_features)
        self.db.flush()
        return db_features

    def _get_or_create_solver_record(self, solver_name: str) -> Solver:
        existing = self.db.query(Solver).filter(Solver.name == solver_name).first()
        if existing:
            return existing
        adapter = solver_registry.get(solver_name)
        solver = Solver(
            name=solver_name,
            display_name=adapter.get_display_name() if adapter else solver_name,
            version=adapter.get_version() if adapter else None,
            availability=(
                SolverAvailability.AVAILABLE if (adapter and adapter.is_available())
                else SolverAvailability.NOT_INSTALLED
            ),
            supports_certificates=adapter.supports_certificates() if adapter else False,
            description=adapter.get_description() if adapter else None,
            website=adapter.get_website() if adapter else None,
        )
        self.db.add(solver)
        self.db.flush()
        return solver
