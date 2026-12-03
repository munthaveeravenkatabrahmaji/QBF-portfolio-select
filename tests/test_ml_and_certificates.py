"""
Tests for ML Difficulty Predictor, Portfolio Selector, and Independent Certificate Verifier.
"""
import pytest
import os
from qbf_engine.parser import QDIMACSParser
from qbf_engine.feature_extractor import QBFFeatureExtractor
from ml.inference.difficulty_predictor import DifficultyPredictionService, RuleBasedPredictor, MLPredictor
from ml.inference.portfolio_selector import PortfolioService, RuleBasedPortfolioSelector
from certificates.checkers.certificate_verifier import IndependentCertificateVerifier


def test_rule_based_difficulty_predictor():
    qdimacs = """c Test QBF
p cnf 2 2
a 1 0
e 2 0
1 2 0
-1 -2 0"""
    parser = QDIMACSParser()
    formula = parser.parse(qdimacs)
    extractor = QBFFeatureExtractor()
    features = extractor.extract(formula)

    predictor = RuleBasedPredictor()
    result = predictor.predict(features)
    assert result.difficulty in ("EASY", "MEDIUM", "HARD")
    assert result.confidence is not None
    assert result.method == "rule_based"


def test_ml_difficulty_predictor():
    models_dir = os.path.join(os.path.dirname(__file__), '..', 'ml', 'models')
    service = DifficultyPredictionService(models_dir=models_dir)

    qdimacs = "p cnf 3 2\na 1 0\ne 2 3 0\n1 2 0\n-1 3 0\n"
    parser = QDIMACSParser()
    formula = parser.parse(qdimacs)
    features = QBFFeatureExtractor().extract(formula)

    result = service.predict(features)
    assert result.difficulty in ("EASY", "MEDIUM", "HARD")
    # Verify fallback or ML mode
    assert result.method in ("DecisionTree", "RandomForest", "rule_based")


def test_portfolio_selector():
    from solvers.baseline import BaselineSolverAdapter
    qdimacs = "p cnf 2 1\ne 1 2 0\n1 2 0\n"
    formula = QDIMACSParser().parse(qdimacs)
    features = QBFFeatureExtractor().extract(formula)

    service = PortfolioService()
    baseline = BaselineSolverAdapter()
    result = service.select(features, difficulty="EASY", available_solvers=[baseline], qdimacs=qdimacs)
    assert result.selected_solver_name == "baseline"
    assert len(result.candidate_solvers) > 0


def test_certificate_verifier():
    verifier = IndependentCertificateVerifier()
    qdimacs = "p cnf 2 1\ne 1 2 0\n1 2 0\n"

    # Test SAT verification with valid assignment x1=True, x2=False
    res = verifier.verify_assignment_certificate(qdimacs, {1: True, 2: False}, "TRUE")
    assert res.is_valid is True
    assert res.status == "VALID"
