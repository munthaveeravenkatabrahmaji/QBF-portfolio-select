"""
QBF Intelligence Platform — QDIMACS Serializer
Converts QBFFormula back to canonical QDIMACS text.
"""
from __future__ import annotations
from qbf_engine.parser import QBFFormula


class QDIMACSSerializer:
    """
    Serializes a QBFFormula to QDIMACS text format.
    """

    def serialize(self, formula: QBFFormula) -> str:
        lines = []

        # Comments
        for comment in formula.comments:
            lines.append(f"c {comment}")

        # Problem line
        num_clauses = len(formula.clauses)
        lines.append(f"p cnf {formula.num_variables} {num_clauses}")

        # Quantifier prefix
        for blk in formula.prefix:
            vars_str = " ".join(str(v) for v in blk.variables)
            lines.append(f"{blk.quantifier} {vars_str} 0")

        # Clauses
        for clause in formula.clauses:
            lits_str = " ".join(str(lit) for lit in clause)
            lines.append(f"{lits_str} 0")

        return "\n".join(lines) + "\n"
