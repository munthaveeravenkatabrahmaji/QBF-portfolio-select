"""
QBF Intelligence Platform — Tests for QBF Engine
Tests: QDIMACS parser, validator, feature extractor
"""
import pytest
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from qbf_engine.parser import QDIMACSParser, QBFFormula, QDIMACSParseError
from qbf_engine.validator import QBFValidator
from qbf_engine.feature_extractor import QBFFeatureExtractor


# ─── Parser Tests ──────────────────────────────────────────────────────────────

class TestQDIMACSParser:
    def setup_method(self):
        self.parser = QDIMACSParser()

    def test_parse_simple_2qbf(self):
        qdimacs = "p cnf 2 2\na 1 0\ne 2 0\n1 2 0\n-1 -2 0\n"
        formula = self.parser.parse(qdimacs)
        assert formula.num_variables == 2
        assert len(formula.clauses) == 2
        assert formula.num_quantifier_blocks == 2
        assert formula.prefix[0].quantifier == 'a'
        assert formula.prefix[1].quantifier == 'e'

    def test_parse_pure_existential(self):
        qdimacs = "p cnf 3 1\ne 1 2 3 0\n1 2 3 0\n"
        formula = self.parser.parse(qdimacs)
        assert formula.num_variables == 3
        assert formula.num_existential == 3
        assert formula.num_universal == 0

    def test_parse_with_comments(self):
        qdimacs = "c This is a comment\nc Another comment\np cnf 1 1\ne 1 0\n1 0\n"
        formula = self.parser.parse(qdimacs)
        assert len(formula.comments) == 2
        assert formula.num_variables == 1

    def test_parse_no_problem_line_raises(self):
        with pytest.raises(QDIMACSParseError):
            self.parser.parse("e 1 0\n1 0\n")

    def test_parse_malformed_problem_line(self):
        with pytest.raises(QDIMACSParseError):
            self.parser.parse("p sat 2 2\n")

    def test_parse_clause_not_terminated(self):
        with pytest.raises(QDIMACSParseError):
            self.parser.parse("p cnf 2 1\ne 1 2 0\n1 2\n")  # missing 0

    def test_parse_empty_formula(self):
        qdimacs = "p cnf 0 0\n"
        formula = self.parser.parse(qdimacs)
        assert formula.num_variables == 0
        assert len(formula.clauses) == 0

    def test_alternations(self):
        qdimacs = "p cnf 4 1\na 1 2 0\ne 3 4 0\n1 3 0\n"
        formula = self.parser.parse(qdimacs)
        assert formula.num_alternations == 1
        assert formula.num_quantifier_blocks == 2


# ─── Validator Tests ────────────────────────────────────────────────────────────

class TestQBFValidator:
    def setup_method(self):
        self.parser = QDIMACSParser()
        self.validator = QBFValidator()

    def parse_and_validate(self, qdimacs):
        formula = self.parser.parse(qdimacs)
        return self.validator.validate(formula)

    def test_valid_formula(self):
        result = self.parse_and_validate(
            "p cnf 2 2\na 1 0\ne 2 0\n1 2 0\n-1 -2 0\n"
        )
        assert result.is_valid

    def test_variable_exceeds_declared_max(self):
        result = self.parse_and_validate(
            "p cnf 2 1\ne 3 0\n3 0\n"  # var 3 > num_vars 2
        )
        assert not result.is_valid
        assert any('3' in e for e in result.errors)

    def test_duplicate_variable_declaration(self):
        result = self.parse_and_validate(
            "p cnf 3 1\na 1 2 0\ne 2 3 0\n1 3 0\n"  # var 2 in both blocks
        )
        assert not result.is_valid

    def test_empty_clause_is_invalid(self):
        formula = self.parser.parse("p cnf 1 1\ne 1 0\n1 0\n")
        # Manually inject an empty clause
        formula.clauses.append([])
        result = self.validator.validate(formula)
        assert not result.is_valid

    def test_warnings_for_clause_count_mismatch(self):
        result = self.parse_and_validate(
            "p cnf 2 5\ne 1 2 0\n1 2 0\n"  # declared 5, found 1
        )
        assert any('clause' in w.lower() for w in result.warnings)


# ─── Feature Extractor Tests ────────────────────────────────────────────────────

class TestQBFFeatureExtractor:
    def setup_method(self):
        self.parser = QDIMACSParser()
        self.extractor = QBFFeatureExtractor()

    def test_extract_basic_features(self):
        formula = self.parser.parse(
            "p cnf 4 3\na 1 2 0\ne 3 4 0\n1 3 0\n-2 4 0\n1 -3 4 0\n"
        )
        features = self.extractor.extract(formula)
        assert features.num_variables == 4
        assert features.num_clauses == 3
        assert features.num_universal == 2
        assert features.num_existential == 2
        assert features.num_quantifier_alternations == 1
        assert features.formula_depth == 2
        assert 0 < features.clause_variable_ratio
        assert features.avg_clause_length > 0

    def test_feature_vector_length(self):
        formula = self.parser.parse("p cnf 2 2\na 1 0\ne 2 0\n1 2 0\n-1 -2 0\n")
        features = self.extractor.extract(formula)
        vec = features.to_ml_vector()
        assert len(vec) == 17  # exactly 17 features

    def test_prefix_structure(self):
        formula = self.parser.parse("p cnf 4 1\na 1 2 0\ne 3 4 0\n1 3 0\n")
        features = self.extractor.extract(formula)
        assert len(features.prefix_structure) == 2
        assert features.prefix_structure[0]['quantifier'] == 'a'
        assert features.prefix_structure[1]['quantifier'] == 'e'


# ─── Baseline Solver Tests ──────────────────────────────────────────────────────

class TestBaselineSolver:
    def setup_method(self):
        from solvers.baseline import BaselineSolverAdapter
        self.solver = BaselineSolverAdapter()
        self.parser = QDIMACSParser()

    def test_solver_always_available(self):
        assert self.solver.is_available()

    def test_trivially_true(self):
        # ∃x : x  (trivially satisfiable)
        qdimacs = "p cnf 1 1\ne 1 0\n1 0\n"
        output = self.solver.solve(qdimacs)
        assert output.result.value == 'TRUE'

    def test_trivially_false(self):
        # ∃x : x ∧ ¬x  (contradiction)
        qdimacs = "p cnf 1 2\ne 1 0\n1 0\n-1 0\n"
        output = self.solver.solve(qdimacs)
        assert output.result.value == 'FALSE'

    def test_2qbf_true(self):
        # ∀x₁ ∃x₂ : (x₁ ∨ x₂) ∧ (¬x₁ ∨ ¬x₂) — TRUE
        qdimacs = "p cnf 2 2\na 1 0\ne 2 0\n1 2 0\n-1 -2 0\n"
        output = self.solver.solve(qdimacs)
        assert output.result.value == 'TRUE'
        assert output.runtime_ms is not None

    def test_too_large_returns_error(self):
        # Instance with too many variables
        vars_str = ' '.join(str(i) for i in range(1, 32))
        qdimacs = f"p cnf 31 1\ne {vars_str} 0\n{vars_str} 0\n"
        output = self.solver.solve(qdimacs)
        assert output.result.value == 'ERROR'

    def test_timeout_not_treated_as_false(self):
        # A formula with 20 variables and tiny timeout must trigger TIMEOUT, never FALSE
        clauses = []
        for i in range(1, 20):
            clauses.append(f"{i} {i+1} 0")
            clauses.append(f"-{i} -{i+1} 0")
        clauses.append("1 0")
        clauses.append("-20 0")
        vars_str = ' '.join(str(i) for i in range(1, 21))
        qdimacs = f"p cnf 20 {len(clauses)}\ne {vars_str} 0\n" + "\n".join(clauses) + "\n"
        output = self.solver.solve(qdimacs, timeout=0.000001)
        assert output.timed_out is True
        assert output.result.value == 'TIMEOUT'

    # ── Canonical Prompt Examples ───────────────────────────────────────
    def test_canonical_example_1_exists_sat(self):
        # p cnf 1 1, e 1 0, 1 0 — TRUE
        output = self.solver.solve("p cnf 1 1\ne 1 0\n1 0\n")
        assert output.result.value == 'TRUE'

    def test_canonical_example_2_forall_unsat(self):
        # p cnf 1 1, a 1 0, 1 0 — FALSE
        output = self.solver.solve("p cnf 1 1\na 1 0\n1 0\n")
        assert output.result.value == 'FALSE'

    def test_canonical_example_3_empty_clause_unsat(self):
        # p cnf 1 1, e 1 0, 0 — FALSE
        output = self.solver.solve("p cnf 1 1\ne 1 0\n0\n")
        assert output.result.value == 'FALSE'

    def test_canonical_example_4_zero_clauses_sat(self):
        # p cnf 1 0, e 1 0 — TRUE
        output = self.solver.solve("p cnf 1 0\ne 1 0\n")
        assert output.result.value == 'TRUE'

    def test_canonical_example_5_forall_exists_sat(self):
        # p cnf 2 1, a 1 0, e 2 0, 1 2 0 — TRUE
        output = self.solver.solve("p cnf 2 1\na 1 0\ne 2 0\n1 2 0\n")
        assert output.result.value == 'TRUE'

    def test_canonical_example_6_exists_forall_sat(self):
        # p cnf 2 1, e 1 0, a 2 0, 1 2 0 — TRUE
        output = self.solver.solve("p cnf 2 1\ne 1 0\na 2 0\n1 2 0\n")
        assert output.result.value == 'TRUE'

    def test_unquantified_formula_implicit_existential(self):
        # Standard QDIMACS: free variables are implicitly existentially quantified in outermost block
        output = self.solver.solve("p cnf 1 1\n1 0\n")
        assert output.result.value == 'TRUE'
        output_unsat = self.solver.solve("p cnf 1 2\n1 0\n-1 0\n")
        assert output_unsat.result.value == 'FALSE'

    def test_multi_clause_single_line_parsing(self):
        qdimacs = "p cnf 2 2\ne 1 2 0\n1 2 0 -1 2 0\n"
        formula = self.parser.parse(qdimacs)
        assert len(formula.clauses) == 2
        out = self.solver.solve(qdimacs)
        assert out.result.value == 'TRUE'
