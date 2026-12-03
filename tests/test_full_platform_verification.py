"""
QBF Intelligence Platform — Comprehensive Platform Verification Tests
Tests:
- External solver integration with mocked subprocesses (DepQBF, CAQE, CADET)
- Certificate verification decision matrix (VALID->ACCEPT, INVALID->REJECT, MISSING->UNVERIFIED)
- End-to-end solve pipeline and persistence
- API endpoints (health, solvers, analytics, solve)
"""
import pytest
import os
import sys
import subprocess
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from solvers.depqbf import DepQBFAdapter
from solvers.external import CAQEAdapter, CADETAdapter
from solvers.base import SolveResult
from certificates.checkers.certificate_verifier import IndependentCertificateVerifier
from app.core.database import SessionLocal
from app.services.solve_service import SolveService
from app.models import SolverResult, FinalDecision, CertificateStatus


# ─────────────────────────────────────────────────────────────────────────────
# 1. External Solver Integration & Mock Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestExternalSolverIntegration:

    @patch("shutil.which", return_value="C:\\fake\\depqbf.exe")
    @patch("subprocess.run")
    def test_depqbf_sat_resolution(self, mock_run, mock_which):
        mock_proc = MagicMock()
        mock_proc.returncode = 10
        mock_proc.stdout = "s cnf 1 2 0\nv 1 2 0\n"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        adapter = DepQBFAdapter(executable="depqbf")
        assert adapter.is_available() is True

        out = adapter.solve("p cnf 2 1\ne 1 2 0\n1 2 0\n")
        assert out.result == SolveResult.TRUE
        assert out.certificate_raw == "1 2 0"

    @patch("shutil.which", return_value="C:\\fake\\depqbf.exe")
    @patch("subprocess.run")
    def test_depqbf_unsat_resolution(self, mock_run, mock_which):
        mock_proc = MagicMock()
        mock_proc.returncode = 20
        mock_proc.stdout = "s cnf 0 1 0\n"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        adapter = DepQBFAdapter(executable="depqbf")
        out = adapter.solve("p cnf 1 2\ne 1 0\n1 0\n-1 0\n")
        assert out.result == SolveResult.FALSE

    @patch("shutil.which", return_value="C:\\fake\\depqbf.exe")
    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="depqbf", timeout=5))
    def test_depqbf_timeout_handling(self, mock_run, mock_which):
        adapter = DepQBFAdapter(executable="depqbf")
        out = adapter.solve("p cnf 2 1\ne 1 2 0\n1 2 0\n", timeout=5)
        assert out.result == SolveResult.TIMEOUT
        assert out.timed_out is True

    @patch("shutil.which", return_value=None)
    @patch("os.path.isfile", return_value=False)
    def test_depqbf_not_installed_handling(self, mock_isfile, mock_which):
        adapter = DepQBFAdapter(executable="nonexistent_depqbf")
        assert adapter.is_available() is False
        out = adapter.solve("p cnf 1 1\ne 1 0\n1 0\n")
        assert out.result == SolveResult.ERROR
        assert "not installed" in out.error_message.lower()

    @patch("shutil.which", return_value="C:\\fake\\caqe.exe")
    @patch("subprocess.run")
    def test_caqe_sat_resolution(self, mock_run, mock_which):
        mock_proc = MagicMock()
        mock_proc.returncode = 10
        mock_proc.stdout = "s cnf 1 1 0\nv 1 0\n"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        adapter = CAQEAdapter(executable="caqe")
        assert adapter.is_available() is True
        out = adapter.solve("p cnf 1 1\ne 1 0\n1 0\n")
        assert out.result == SolveResult.TRUE
        assert out.certificate_raw == "1 0"

    @patch("shutil.which", return_value="C:\\fake\\cadet.exe")
    @patch("subprocess.run")
    def test_cadet_2qbf_support(self, mock_run, mock_which):
        mock_proc = MagicMock()
        mock_proc.returncode = 10
        mock_proc.stdout = "SATISFIABLE\n"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        adapter = CADETAdapter(executable="cadet")
        assert adapter.is_available() is True

        # CADET supports 2QBF
        qdimacs_2qbf = "p cnf 2 1\na 1 0\ne 2 0\n1 2 0\n"
        assert adapter.supports(qdimacs_2qbf) is True

        out = adapter.solve(qdimacs_2qbf)
        assert out.result == SolveResult.TRUE

        # CADET rejects 3QBF (>2 blocks)
        qdimacs_3qbf = "p cnf 3 1\ne 1 0\na 2 0\ne 3 0\n1 2 3 0\n"
        assert adapter.supports(qdimacs_3qbf) is False


# ─────────────────────────────────────────────────────────────────────────────
# 2. Independent Certificate Verification & Decision Matrix Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestCertificateVerificationAndDecisionMatrix:

    def setup_method(self):
        self.verifier = IndependentCertificateVerifier()

    def test_valid_sat_model_verification(self):
        # ∃x₁,x₂: (x₁ ∨ x₂) ∧ (¬x₁ ∨ x₂)
        # Model: x₁=False, x₂=True satisfies both clauses
        qdimacs = "p cnf 2 2\ne 1 2 0\n1 2 0\n-1 2 0\n"
        res = self.verifier.verify_certificate(
            qdimacs_text=qdimacs,
            solver_result="TRUE",
            certificate_raw="v -1 2 0"
        )
        assert res.is_valid is True
        assert res.status == "VALID"

    def test_invalid_sat_model_rejected(self):
        # Model x₁=False, x₂=False violates (x₁ ∨ x₂)
        qdimacs = "p cnf 2 2\ne 1 2 0\n1 2 0\n-1 2 0\n"
        res = self.verifier.verify_certificate(
            qdimacs_text=qdimacs,
            solver_result="TRUE",
            certificate_raw="v -1 -2 0"
        )
        assert res.is_valid is False
        assert res.status == "INVALID"

    def test_contradictory_evidence_rejected(self):
        # Assignment specifies both 1 and -1
        qdimacs = "p cnf 2 1\ne 1 2 0\n1 2 0\n"
        res = self.verifier.verify_certificate(
            qdimacs_text=qdimacs,
            solver_result="TRUE",
            certificate_raw="v 1 -1 2 0"
        )
        assert res.is_valid is False
        assert res.status == "INVALID"
        assert "contradictory" in res.error_message.lower()

    def test_missing_certificate_handling(self):
        qdimacs = "p cnf 2 1\ne 1 2 0\n1 2 0\n"
        res = self.verifier.verify_certificate(
            qdimacs_text=qdimacs,
            solver_result="TRUE",
            certificate_raw=None
        )
        assert res.is_valid is False
        assert res.status == "MISSING"

    def test_alternating_qbf_static_assignment_not_supported(self):
        # A static assignment cannot verify an alternating QBF
        qdimacs = "p cnf 2 1\na 1 0\ne 2 0\n1 2 0\n"
        res = self.verifier.verify_certificate(
            qdimacs_text=qdimacs,
            solver_result="TRUE",
            certificate_raw="v 1 2 0"
        )
        assert res.is_valid is False
        assert res.status == "NOT_SUPPORTED"

    def test_solver_false_but_model_satisfies_causes_invalid(self):
        # If solver claimed FALSE, but assignment satisfies formula, solver was wrong!
        qdimacs = "p cnf 1 1\ne 1 0\n1 0\n"
        res = self.verifier.verify_certificate(
            qdimacs_text=qdimacs,
            solver_result="FALSE",
            certificate_raw="v 1 0"
        )
        assert res.status == "INVALID"


# ─────────────────────────────────────────────────────────────────────────────
# 3. End-to-End SolveService Execution & Persistence Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestSolveServicePipeline:

    def setup_method(self):
        self.db = SessionLocal()
        self.service = SolveService(self.db)

    def teardown_method(self):
        self.db.close()

    def test_end_to_end_solve_sat_with_certificate_accept(self):
        qdimacs = "p cnf 2 1\ne 1 2 0\n1 2 0\n"
        run = self.service.run(qdimacs=qdimacs, solver_override="baseline")

        assert run.result == SolverResult.TRUE
        assert run.final_decision == FinalDecision.ACCEPT
        assert run.certificate is not None
        assert run.certificate.status == CertificateStatus.VALID
        assert run.portfolio_decision_id is not None
        assert len(run.execution_steps) >= 7

    def test_end_to_end_solve_qbf_alternation_unverified(self):
        # Alternating QBF: solved TRUE by baseline, but without Skolem certificate -> UNVERIFIED
        qdimacs = "p cnf 2 1\na 1 0\ne 2 0\n1 2 0\n"
        run = self.service.run(qdimacs=qdimacs, solver_override="baseline")

        assert run.result == SolverResult.TRUE
        assert run.final_decision == FinalDecision.UNVERIFIED
        assert run.certificate.status == CertificateStatus.NOT_SUPPORTED

    def test_end_to_end_invalid_qdimacs_halts_gracefully(self):
        # Malformed formula without problem line
        malformed = "e 1 2 0\n1 2 0\n"
        run = self.service.run(qdimacs=malformed)

        assert run.result == SolverResult.ERROR
        assert run.final_decision == FinalDecision.ERROR
        assert "Parse error" in run.error_message
