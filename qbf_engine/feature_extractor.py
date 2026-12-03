"""
QBF Intelligence Platform — Feature Extractor
Extracts structural features from QBFFormula for ML and difficulty prediction.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from collections import Counter
from qbf_engine.parser import QBFFormula


@dataclass
class QBFFeatureVector:
    num_variables: int
    num_clauses: int
    num_universal: int
    num_existential: int
    num_quantifier_blocks: int
    num_quantifier_alternations: int
    clause_variable_ratio: float
    avg_clause_length: float
    min_clause_length: int
    max_clause_length: int
    positive_literals: int
    negative_literals: int
    max_variable_occurrences: int
    min_variable_occurrences: int
    avg_variable_occurrences: float
    universal_ratio: float
    prefix_structure: List[Dict[str, Any]]
    formula_depth: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "num_variables": self.num_variables,
            "num_clauses": self.num_clauses,
            "num_universal": self.num_universal,
            "num_existential": self.num_existential,
            "num_quantifier_blocks": self.num_quantifier_blocks,
            "num_quantifier_alternations": self.num_quantifier_alternations,
            "clause_variable_ratio": self.clause_variable_ratio,
            "avg_clause_length": self.avg_clause_length,
            "min_clause_length": self.min_clause_length,
            "max_clause_length": self.max_clause_length,
            "positive_literals": self.positive_literals,
            "negative_literals": self.negative_literals,
            "max_variable_occurrences": self.max_variable_occurrences,
            "min_variable_occurrences": self.min_variable_occurrences,
            "avg_variable_occurrences": self.avg_variable_occurrences,
            "universal_ratio": self.universal_ratio,
            "formula_depth": self.formula_depth,
        }

    def to_ml_vector(self) -> List[float]:
        """Returns a flat numeric vector for ML input (excluding prefix_structure)."""
        return [
            float(self.num_variables),
            float(self.num_clauses),
            float(self.num_universal),
            float(self.num_existential),
            float(self.num_quantifier_blocks),
            float(self.num_quantifier_alternations),
            self.clause_variable_ratio,
            self.avg_clause_length,
            float(self.min_clause_length),
            float(self.max_clause_length),
            float(self.positive_literals),
            float(self.negative_literals),
            float(self.max_variable_occurrences),
            float(self.min_variable_occurrences),
            self.avg_variable_occurrences,
            self.universal_ratio,
            float(self.formula_depth),
        ]


class QBFFeatureExtractor:
    """
    Extracts structural features from a QBFFormula.
    Version: 1.0.0
    """
    VERSION = "1.0.0"

    def extract(self, formula: QBFFormula) -> QBFFeatureVector:
        clauses = formula.clauses

        # Clause length statistics
        if clauses:
            clause_lengths = [len(c) for c in clauses]
            avg_clause_length = sum(clause_lengths) / len(clause_lengths)
            min_clause_length = min(clause_lengths)
            max_clause_length = max(clause_lengths)
        else:
            avg_clause_length = 0.0
            min_clause_length = 0
            max_clause_length = 0

        # Literal statistics
        positive_literals = 0
        negative_literals = 0
        var_occurrence: Counter = Counter()
        for clause in clauses:
            for lit in clause:
                if lit > 0:
                    positive_literals += 1
                else:
                    negative_literals += 1
                var_occurrence[abs(lit)] += 1

        if var_occurrence:
            max_occ = max(var_occurrence.values())
            min_occ = min(var_occurrence.values())
            avg_occ = sum(var_occurrence.values()) / len(var_occurrence)
        else:
            max_occ = 0
            min_occ = 0
            avg_occ = 0.0

        # Clause/variable ratio
        cv_ratio = (
            len(clauses) / formula.num_variables
            if formula.num_variables > 0 else 0.0
        )

        # Universal ratio
        univ_ratio = (
            formula.num_universal / formula.num_variables
            if formula.num_variables > 0 else 0.0
        )

        # Prefix structure
        prefix_structure = [
            {
                "quantifier": blk.quantifier,
                "count": len(blk.variables),
                "variables": blk.variables,
            }
            for blk in formula.prefix
        ]

        # Formula depth = number of quantifier alternations + 1
        formula_depth = formula.num_alternations + 1 if formula.prefix else 0

        return QBFFeatureVector(
            num_variables=formula.num_variables,
            num_clauses=len(clauses),
            num_universal=formula.num_universal,
            num_existential=formula.num_existential,
            num_quantifier_blocks=formula.num_quantifier_blocks,
            num_quantifier_alternations=formula.num_alternations,
            clause_variable_ratio=round(cv_ratio, 4),
            avg_clause_length=round(avg_clause_length, 4),
            min_clause_length=min_clause_length,
            max_clause_length=max_clause_length,
            positive_literals=positive_literals,
            negative_literals=negative_literals,
            max_variable_occurrences=max_occ,
            min_variable_occurrences=min_occ,
            avg_variable_occurrences=round(avg_occ, 4),
            universal_ratio=round(univ_ratio, 4),
            prefix_structure=prefix_structure,
            formula_depth=formula_depth,
        )
