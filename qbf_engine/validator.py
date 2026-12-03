"""
QBF Intelligence Platform — QDIMACS Validator
Validates a parsed QBFFormula for structural correctness.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List
from qbf_engine.parser import QBFFormula


@dataclass
class ValidationResult:
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class QBFValidator:
    """
    Validates a QBFFormula against QDIMACS correctness rules.
    Does NOT send invalid QBFs to external solvers.
    """

    def validate(self, formula: QBFFormula) -> ValidationResult:
        errors: List[str] = []
        warnings: List[str] = []

        declared = formula.all_declared_variables

        # ── Variable numbering ───────────────────────
        for blk in formula.prefix:
            for v in blk.variables:
                if v > formula.num_variables:
                    errors.append(
                        f"Variable {v} in quantifier block exceeds declared max {formula.num_variables}"
                    )
                if v <= 0:
                    errors.append(f"Non-positive variable {v} in quantifier block")

        # ── Duplicate variable declarations ─────────
        all_vars_in_prefix: List[int] = []
        for blk in formula.prefix:
            all_vars_in_prefix.extend(blk.variables)

        seen: set = set()
        for v in all_vars_in_prefix:
            if v in seen:
                errors.append(f"Variable {v} declared in multiple quantifier blocks")
            seen.add(v)

        # ── Clause validation ────────────────────────
        for idx, clause in enumerate(formula.clauses, start=1):
            clause_lits_seen = set()
            for lit in clause:
                var = abs(lit)
                if var == 0:
                    errors.append(f"Clause {idx}: literal 0 is not allowed")
                if var > formula.num_variables:
                    errors.append(
                        f"Clause {idx}: literal {lit} references variable {var} "
                        f"which exceeds declared max {formula.num_variables}"
                    )
                if var not in declared:
                    warnings.append(
                        f"Clause {idx}: variable {var} used but not declared in any quantifier block"
                    )
                if lit in clause_lits_seen:
                    warnings.append(f"Clause {idx}: duplicate literal {lit} in clause")
                if -lit in clause_lits_seen:
                    warnings.append(f"Clause {idx}: contradictory literals ({lit} and {-lit}) - clause is a tautology")
                clause_lits_seen.add(lit)

        # ── Clause count mismatch ─────────────────
        if len(formula.clauses) != formula.num_clauses:
            warnings.append(
                f"Declared clause count is {formula.num_clauses} but found {len(formula.clauses)} clauses"
            )

        # ── Empty formula ─────────────────────────
        if formula.num_variables == 0:
            warnings.append("Formula has 0 variables")
        if formula.num_clauses == 0:
            warnings.append("Formula has 0 clauses (trivially satisfiable)")

        # ── Free variables ────────────────────────
        used_vars: set = set()
        for clause in formula.clauses:
            for lit in clause:
                used_vars.add(abs(lit))

        free_vars = used_vars - declared
        if free_vars:
            warnings.append(f"Variables used in clauses but not in prefix: {sorted(free_vars)}")

        unused_vars = declared - used_vars
        if unused_vars:
            warnings.append(f"Variables declared in prefix but unused in clauses: {sorted(unused_vars)}")

        # ── Empty clauses ──────────────────────────
        empty_clause_indices = [i + 1 for i, c in enumerate(formula.clauses) if not c]
        if empty_clause_indices:
            errors.append(f"Empty clauses found at positions: {empty_clause_indices}")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )
