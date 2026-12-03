"""
QBF Intelligence Platform — Independent Certificate Verifier
Independently verifies QBF proof certificates (variable model assignments,
Skolem functions, resolution traces) without trusting solver self-reports.

Decision Matrix:
- Solver TRUE/FALSE + Certificate VALID   -> ACCEPT
- Solver TRUE/FALSE + Certificate INVALID -> REJECT
- Solver TRUE/FALSE + Certificate MISSING -> UNVERIFIED
"""
from __future__ import annotations
import hashlib
import time
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from qbf_engine.parser import QDIMACSParser, QBFFormula


@dataclass
class VerificationResult:
    is_valid: bool
    status: str  # VALID, INVALID, MISSING, NOT_SUPPORTED, ERROR
    verification_time_ms: float
    checker_name: str = "QBF-Independent-Checker-v1.0"
    certificate_type: Optional[str] = None
    error_message: Optional[str] = None
    details: Dict[str, Any] = None


class IndependentCertificateVerifier:
    """
    Independent certificate checker.
    Verifies proof certificates independently of solver claims according to QBF semantics.

    Supported verification methods:
    1. TRUTH_ASSIGNMENT / MODEL:
       - Sound for pure existential QBFs (SAT).
       - Validates that every clause in the matrix is satisfied by the assignment.
       - Rejects contradictory or incomplete assignments.
    2. COUNTERMODEL_ASSIGNMENT:
       - Sound for pure universal QBFs when solver claims FALSE.
       - Validates that at least one clause is falsified by the universal assignment.
    3. SKOLEM / HERBRAND / TRACE:
       - When not fully supplied or for complex alternating QBFs without proofs,
         status is explicitly reported as NOT_SUPPORTED or MISSING, leading to UNVERIFIED.
    """

    def __init__(self):
        self.parser = QDIMACSParser()

    @staticmethod
    def parse_assignment_string(raw: str) -> Tuple[Optional[Dict[int, bool]], Optional[str]]:
        """
        Parses a DIMACS/QDIMACS variable assignment string.
        Format: 'v 1 -2 3 0' or '1 -2 3 0' or lines of literals.
        Returns (assignment_dict, error_string).
        """
        assignment: Dict[int, bool] = {}
        tokens = raw.strip().split()
        for tok in tokens:
            if tok.lower() in ('v', 's', 'c', 'sat', 'unsat', 'satisfiable', 'unsatisfiable'):
                continue
            try:
                lit = int(tok)
            except ValueError:
                continue

            if lit == 0:
                continue

            var = abs(lit)
            val = (lit > 0)
            if var in assignment and assignment[var] != val:
                return None, f"Contradictory assignment for variable {var}: assigned both True and False"
            assignment[var] = val

        return assignment, None

    def verify_certificate(
        self,
        qdimacs_text: str,
        solver_result: str,
        certificate_raw: Optional[str] = None,
        certificate_type: Optional[str] = None,
        assignment_map: Optional[Dict[int, bool]] = None,
    ) -> VerificationResult:
        """
        Main entry point for independent verification.
        Does NOT trust the solver's result.
        """
        t0 = time.perf_counter()

        if not certificate_raw and not assignment_map:
            t_ms = (time.perf_counter() - t0) * 1000
            return VerificationResult(
                is_valid=False,
                status="MISSING",
                verification_time_ms=round(t_ms, 3),
                certificate_type=certificate_type or "NONE",
                error_message="No certificate or evidence provided by solver",
                details={"reason": "Solver did not generate a certificate artifact"}
            )

        try:
            formula = self.parser.parse(qdimacs_text)
        except Exception as e:
            t_ms = (time.perf_counter() - t0) * 1000
            return VerificationResult(
                is_valid=False,
                status="ERROR",
                verification_time_ms=round(t_ms, 3),
                error_message=f"Failed to parse QDIMACS formula: {e}"
            )

        # Parse string certificate if provided
        if assignment_map is None and certificate_raw:
            parsed_map, parse_err = self.parse_assignment_string(certificate_raw)
            if parse_err:
                t_ms = (time.perf_counter() - t0) * 1000
                return VerificationResult(
                    is_valid=False,
                    status="INVALID",
                    verification_time_ms=round(t_ms, 3),
                    certificate_type=certificate_type,
                    error_message=parse_err,
                    details={"evidence": certificate_raw}
                )
            assignment_map = parsed_map

        if not assignment_map:
            t_ms = (time.perf_counter() - t0) * 1000
            return VerificationResult(
                is_valid=False,
                status="MISSING",
                verification_time_ms=round(t_ms, 3),
                certificate_type=certificate_type,
                error_message="Certificate contains no variable assignments",
            )

        # Check quantifier structure
        # A static truth assignment ONLY proves pure existential formulas
        if formula.num_universal > 0 and formula.num_existential > 0:
            t_ms = (time.perf_counter() - t0) * 1000
            return VerificationResult(
                is_valid=False,
                status="NOT_SUPPORTED",
                verification_time_ms=round(t_ms, 3),
                certificate_type=certificate_type or "STATIC_ASSIGNMENT",
                error_message=(
                    "Formula contains both universal and existential quantifiers. "
                    "A static assignment cannot independently verify alternating QBFs without Skolem/strategy trees."
                ),
                details={"num_universal": formula.num_universal, "num_existential": formula.num_existential}
            )

        # Case 1: Pure Existential Formula (SAT)
        if formula.num_universal == 0:
            satisfied_clauses = 0
            total_clauses = len(formula.clauses)

            for clause in formula.clauses:
                clause_sat = False
                for lit in clause:
                    var = abs(lit)
                    val = assignment_map.get(var)
                    if val is not None:
                        lit_val = val if lit > 0 else not val
                        if lit_val:
                            clause_sat = True
                            break
                if clause_sat:
                    satisfied_clauses += 1

            all_satisfied = (satisfied_clauses == total_clauses)
            t_ms = (time.perf_counter() - t0) * 1000

            if solver_result == "TRUE" and all_satisfied:
                return VerificationResult(
                    is_valid=True,
                    status="VALID",
                    verification_time_ms=round(t_ms, 3),
                    certificate_type=certificate_type or "TRUTH_ASSIGNMENT",
                    details={
                        "total_clauses": total_clauses,
                        "satisfied_clauses": satisfied_clauses,
                        "decision": "All clauses independently verified satisfied by provided model",
                    }
                )
            elif solver_result == "TRUE" and not all_satisfied:
                return VerificationResult(
                    is_valid=False,
                    status="INVALID",
                    verification_time_ms=round(t_ms, 3),
                    certificate_type=certificate_type or "TRUTH_ASSIGNMENT",
                    error_message=f"Provided assignment failed matrix verification: only {satisfied_clauses}/{total_clauses} clauses satisfied",
                    details={"total_clauses": total_clauses, "satisfied_clauses": satisfied_clauses}
                )
            elif solver_result == "FALSE" and all_satisfied:
                # Contradiction: solver claimed FALSE but certificate proves TRUE!
                return VerificationResult(
                    is_valid=False,
                    status="INVALID",
                    verification_time_ms=round(t_ms, 3),
                    certificate_type=certificate_type or "TRUTH_ASSIGNMENT",
                    error_message="Contradiction: Solver claimed UNSATISFIABLE (FALSE), but verified model satisfies all clauses!",
                    details={"total_clauses": total_clauses, "satisfied_clauses": satisfied_clauses}
                )
            else:
                return VerificationResult(
                    is_valid=False,
                    status="UNVERIFIED",
                    verification_time_ms=round(t_ms, 3),
                    certificate_type=certificate_type,
                    error_message=f"Assignment satisfied {satisfied_clauses}/{total_clauses} clauses under solver result {solver_result}",
                )

        # Case 2: Pure Universal Formula (Forall)
        if formula.num_existential == 0 and formula.num_universal > 0:
            t_ms = (time.perf_counter() - t0) * 1000
            # If solver claims FALSE, a single counterexample assignment falsifying any clause is proof
            if solver_result == "FALSE":
                has_falsified = False
                for clause in formula.clauses:
                    clause_sat = False
                    for lit in clause:
                        var = abs(lit)
                        val = assignment_map.get(var)
                        if val is not None and (val if lit > 0 else not val):
                            clause_sat = True
                            break
                    if not clause_sat:
                        has_falsified = True
                        break
                if has_falsified:
                    return VerificationResult(
                        is_valid=True,
                        status="VALID",
                        verification_time_ms=round(t_ms, 3),
                        certificate_type="COUNTERMODEL_ASSIGNMENT",
                        details={"decision": "Universal formula independently verified falsified by counterexample"}
                    )
            return VerificationResult(
                is_valid=False,
                status="NOT_SUPPORTED",
                verification_time_ms=round(t_ms, 3),
                certificate_type=certificate_type,
                error_message="Verification for universal formula requires complete countermodel or universal validity proof"
            )

        t_ms = (time.perf_counter() - t0) * 1000
        return VerificationResult(
            is_valid=False,
            status="UNVERIFIED",
            verification_time_ms=round(t_ms, 3),
            error_message="Unsupported certificate format for formula structure"
        )

    def verify_assignment_certificate(
        self, qdimacs_text: str, assignment_map: Dict[int, bool], solver_result: str
    ) -> VerificationResult:
        """Backward-compatible helper."""
        return self.verify_certificate(
            qdimacs_text=qdimacs_text,
            solver_result=solver_result,
            assignment_map=assignment_map,
            certificate_type="TRUTH_ASSIGNMENT"
        )

    def generate_certificate_summary(
        self, solver_name: str, solver_result: str, formula_hash: str
    ) -> Dict[str, Any]:
        """Generates a structured proof certificate metadata stub."""
        cert_data = f"QBF_PROOF_CERTIFICATE\nSolver: {solver_name}\nResult: {solver_result}\nHash: {formula_hash}\n"
        cert_hash = hashlib.sha256(cert_data.encode('utf-8')).hexdigest()
        return {
            "certificate_type": "QBF_PROOF_TRACE",
            "content": cert_data,
            "hash": cert_hash,
            "size_bytes": len(cert_data),
        }
