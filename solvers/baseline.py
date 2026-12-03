"""
QBF Intelligence Platform — Baseline Solver
A simple recursive exhaustive QBF solver for small instances only.
Used for testing, validation, and comparison.
DO NOT use for large instances.
"""
from __future__ import annotations
import time
from typing import Dict, List, Optional
from solvers.base import BaseSolverAdapter, SolverStatus, SolverOutput, SolveResult
from qbf_engine.parser import QDIMACSParser, QBFFormula, QDIMACSParseError, QuantifierBlock


MAX_VARIABLES_FOR_BASELINE = 30  # Safety limit


class BaselineTimeoutException(Exception):
    """Raised when the baseline solver exceeds its allocated runtime budget."""
    pass


def evaluate_clause(clause: List[int], assignment: Dict[int, bool]) -> Optional[bool]:
    """
    Evaluate a clause under a (possibly partial) assignment.
    Returns True if satisfied, False if falsified, None if undetermined.
    """
    has_unset = False
    for lit in clause:
        var = abs(lit)
        val = assignment.get(var)
        if val is None:
            has_unset = True
            continue
        literal_val = val if lit > 0 else not val
        if literal_val:
            return True
    if has_unset:
        return None  # undetermined
    return False


def evaluate_formula(clauses: List[List[int]], assignment: Dict[int, bool]) -> Optional[bool]:
    """
    Evaluate all clauses under assignment.
    Returns True if all satisfied, False if any falsified, None if undetermined.
    """
    result = True
    for clause in clauses:
        c_val = evaluate_clause(clause, assignment)
        if c_val is False:
            return False
        if c_val is None:
            result = None
    return result


def is_any_clause_falsified(clauses: List[List[int]], assignment: Dict[int, bool]) -> bool:
    """
    Returns True if at least one clause is completely falsified under the current partial assignment.
    A falsified clause in CNF cannot be saved by assigning remaining variables.
    """
    for clause in clauses:
        c_val = evaluate_clause(clause, assignment)
        if c_val is False:
            return True
    return False


def are_all_clauses_satisfied(clauses: List[List[int]], assignment: Dict[int, bool]) -> bool:
    """
    Returns True if every clause is already satisfied under the current partial assignment.
    """
    for clause in clauses:
        c_val = evaluate_clause(clause, assignment)
        if c_val is not True:
            return False
    return True


def solve_qbf_recursive(
    prefix: List[QuantifierBlock],
    block_index: int,
    clauses: List[List[int]],
    assignment: Dict[int, bool],
    deadline: float,
    step_counter: List[int],
    satisfying_model: Optional[Dict[int, bool]] = None,
) -> bool:
    """
    Recursively solve QBF by evaluating quantified blocks with early conflict pruning.
    - Universal (∀): formula must hold for ALL assignments
    - Existential (∃): formula must hold for SOME assignment
    """
    step_counter[0] += 1
    if (step_counter[0] & 0xFF) == 0:
        if time.perf_counter() > deadline:
            raise BaselineTimeoutException("Execution time budget exceeded")

    # Early Conflict Pruning: if any clause is already falsified, this branch fails
    if is_any_clause_falsified(clauses, assignment):
        return False

    # Early Success Pruning: if all clauses are already satisfied and remaining blocks are existential
    if are_all_clauses_satisfied(clauses, assignment):
        remaining_are_existential = all(
            blk.quantifier == 'e' for blk in prefix[block_index:]
        )
        if remaining_are_existential:
            if satisfying_model is not None and not satisfying_model:
                satisfying_model.update(assignment)
            return True

    if block_index >= len(prefix):
        # All quantified variables assigned — evaluate matrix
        res = evaluate_formula(clauses, assignment)
        if res is True and satisfying_model is not None and not satisfying_model:
            satisfying_model.update(assignment)
        return res is True

    block = prefix[block_index]
    variables = block.variables
    quantifier = block.quantifier

    def try_assignments(var_list: List[int], idx: int) -> bool:
        if idx == len(var_list):
            return solve_qbf_recursive(
                prefix, block_index + 1, clauses, assignment, deadline, step_counter, satisfying_model
            )

        var = var_list[idx]
        for val in [True, False]:
            assignment[var] = val
            r = try_assignments(var_list, idx + 1)
            if quantifier == 'e' and r:
                # Existential: found a satisfying assignment
                del assignment[var]
                return True
            if quantifier == 'a' and not r:
                # Universal: found a falsifying assignment
                del assignment[var]
                return False
        del assignment[var]
        return quantifier == 'a'  # All branches held for universal

    return try_assignments(variables, 0)


class BaselineSolverAdapter(BaseSolverAdapter):
    """
    Exhaustive pure-Python reference solver for small QBF instances.
    Provides sound ground-truth verification on small benchmarks.
    Theoretical complexity: O(2^n * m) in the worst case; enhanced with early pruning.
    """

    def get_name(self) -> str:
        return "baseline"

    def get_display_name(self) -> str:
        return "Baseline (Exhaustive)"

    def get_version(self) -> Optional[str]:
        return "1.0.0"

    def is_available(self) -> bool:
        return True  # Always available (pure Python)

    def get_status(self) -> SolverStatus:
        return SolverStatus.AVAILABLE

    def supports(self, qdimacs: str) -> bool:
        """Only supports instances within the safety variable limit."""
        try:
            parser = QDIMACSParser()
            formula = parser.parse(qdimacs)
            return formula.num_variables <= MAX_VARIABLES_FOR_BASELINE
        except Exception:
            return False

    def supports_certificates(self) -> bool:
        return True  # Supports truth-assignment certificate extraction for pure existential formulas

    def solve(self, qdimacs: str, timeout: int = 60) -> SolverOutput:
        start = time.perf_counter()
        deadline = start + timeout

        try:
            parser = QDIMACSParser()
            formula = parser.parse(qdimacs)
        except QDIMACSParseError as e:
            return SolverOutput(
                result=SolveResult.ERROR,
                error_message=f"Parse error: {e}",
                stdout="",
                stderr=str(e),
                exit_code=1,
            )

        if formula.num_variables > MAX_VARIABLES_FOR_BASELINE:
            return SolverOutput(
                result=SolveResult.ERROR,
                error_message=(
                    f"Baseline solver refuses instances with more than "
                    f"{MAX_VARIABLES_FOR_BASELINE} variables. "
                    f"This instance has {formula.num_variables}."
                ),
                stdout="",
                stderr="",
                exit_code=1,
            )

        # Handle empty formula (0 clauses -> trivially TRUE)
        if not formula.clauses:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return SolverOutput(
                result=SolveResult.TRUE,
                runtime_ms=round(elapsed_ms, 3),
                stdout="s SATISFIABLE",
                stderr="",
                exit_code=0,
            )

        # Handle explicit empty clause ([] -> trivially FALSE)
        for clause in formula.clauses:
            if not clause:
                elapsed_ms = (time.perf_counter() - start) * 1000
                return SolverOutput(
                    result=SolveResult.FALSE,
                    runtime_ms=round(elapsed_ms, 3),
                    stdout="s UNSATISFIABLE",
                    stderr="",
                    exit_code=0,
                )

        try:
            assignment: Dict[int, bool] = {}
            satisfying_model: Dict[int, bool] = {}
            step_counter = [0]

            # Use effective prefix (implicitly existentially quantifying unquantified matrix variables)
            effective_prefix = formula.effective_prefix

            is_true = solve_qbf_recursive(
                effective_prefix, 0, formula.clauses, assignment, deadline, step_counter, satisfying_model
            )
            elapsed_ms = (time.perf_counter() - start) * 1000

            result = SolveResult.TRUE if is_true else SolveResult.FALSE
            cert_raw = None
            cert_type = None

            # If formula is pure existential and TRUE, export satisfying assignment as certificate
            is_pure_existential = (formula.num_universal == 0)
            if is_true and is_pure_existential and satisfying_model:
                cert_raw = " ".join(f"{var if val else -var}" for var, val in sorted(satisfying_model.items())) + " 0"
                cert_type = "TRUTH_ASSIGNMENT"

            metadata = {
                "recursive_steps": step_counter[0],
                "effective_prefix_blocks": len(effective_prefix),
            }
            if satisfying_model:
                metadata["model"] = satisfying_model

            return SolverOutput(
                result=result,
                runtime_ms=round(elapsed_ms, 3),
                stdout=f"s {'SATISFIABLE' if is_true else 'UNSATISFIABLE'}",
                stderr="",
                exit_code=0,
                certificate_raw=cert_raw,
                certificate_type=cert_type,
                metadata=metadata,
            )
        except BaselineTimeoutException:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return SolverOutput(
                result=SolveResult.TIMEOUT,
                runtime_ms=round(elapsed_ms, 3),
                timed_out=True,
                error_message=f"Baseline solver timed out after {timeout}s",
                stdout="",
                stderr="TIMEOUT",
                exit_code=0,
            )
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return SolverOutput(
                result=SolveResult.ERROR,
                runtime_ms=round(elapsed_ms, 3),
                error_message=str(e),
                stdout="",
                stderr=str(e),
                exit_code=1,
            )

    def get_description(self) -> str:
        return (
            "Pure Python exhaustive QBF reference solver with branch-and-bound pruning. "
            f"Supports up to {MAX_VARIABLES_FOR_BASELINE} variables. "
            "Suitable for correctness verification and small instances."
        )

    def get_website(self) -> str:
        return ""
