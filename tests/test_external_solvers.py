import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import pytest
from solvers.registry import solver_registry
from solvers.base import SolveResult, SolverStatus


def test_solver_registry_contains_available_external_solvers():
    depqbf = solver_registry.get("depqbf")
    assert depqbf is not None
    assert depqbf.is_available() is True
    assert depqbf.get_status() == SolverStatus.AVAILABLE
    assert "DepQBF" in (depqbf.get_version() or "")

    cadet = solver_registry.get("cadet")
    assert cadet is not None
    assert cadet.is_available() is True
    assert cadet.get_status() == SolverStatus.AVAILABLE
    assert "CADET" in (cadet.get_version() or "")

    caqe = solver_registry.get("caqe")
    assert caqe is not None
    assert caqe.is_available() is True
    assert caqe.get_status() == SolverStatus.AVAILABLE
    assert "CAQE" in (caqe.get_version() or "")


def test_depqbf_solves_sat_and_unsat():
    depqbf = solver_registry.get("depqbf")
    assert depqbf.is_available()

    sat_qdimacs = """p cnf 2 2
a 1 0
e 2 0
1 2 0
-1 2 0
"""
    unsat_qdimacs = """p cnf 1 2
e 1 0
1 0
-1 0
"""
    sat_out = depqbf.solve(sat_qdimacs, timeout=10)
    assert sat_out.result == SolveResult.TRUE
    assert sat_out.runtime_ms > 0

    unsat_out = depqbf.solve(unsat_qdimacs, timeout=10)
    assert unsat_out.result == SolveResult.FALSE
    assert unsat_out.runtime_ms > 0


def test_cadet_solves_sat_and_unsat():
    cadet = solver_registry.get("cadet")
    assert cadet.is_available()

    sat_qdimacs = """p cnf 2 2
a 1 0
e 2 0
1 2 0
-1 2 0
"""
    unsat_qdimacs = """p cnf 1 2
e 1 0
1 0
-1 0
"""
    sat_out = cadet.solve(sat_qdimacs, timeout=10)
    assert sat_out.result == SolveResult.TRUE
    assert sat_out.runtime_ms > 0

    unsat_out = cadet.solve(unsat_qdimacs, timeout=10)
    assert unsat_out.result == SolveResult.FALSE
    assert unsat_out.runtime_ms > 0


def test_caqe_solves_sat_and_unsat():
    caqe = solver_registry.get("caqe")
    assert caqe.is_available()

    sat_qdimacs = """p cnf 2 2
a 1 0
e 2 0
1 2 0
-1 -2 0
"""
    unsat_qdimacs = """p cnf 1 2
e 1 0
1 0
-1 0
"""
    sat_out = caqe.solve(sat_qdimacs, timeout=10)
    assert sat_out.result == SolveResult.TRUE
    assert sat_out.runtime_ms > 0

    unsat_out = caqe.solve(unsat_qdimacs, timeout=10)
    assert unsat_out.result == SolveResult.FALSE
    assert unsat_out.runtime_ms > 0


def test_auto_convert_and_solve_manual_questions():
    from qbf_engine.input_converter import auto_convert
    depqbf = solver_registry.get("depqbf")

    # 1. Natural language question
    q1 = "Is (x or y) and (not x or not y) satisfiable?"
    res1 = auto_convert(q1)
    assert res1.success is True
    out1 = depqbf.solve(res1.qdimacs)
    assert out1.result == SolveResult.TRUE

    # 2. Universal question template
    q2 = "Does every possible value of x have a corresponding y?"
    res2 = auto_convert(q2)
    assert res2.success is True
    out2 = depqbf.solve(res2.qdimacs)
    assert out2.result == SolveResult.TRUE

    # 3. Numerical subset sum
    q3 = "Numbers: 2,4,6,8. Is there a subset whose sum is 10?"
    res3 = auto_convert(q3)
    assert res3.success is True
    out3 = depqbf.solve(res3.qdimacs)
    assert out3.result == SolveResult.TRUE

    # 4. Quantified mathematical expression
    q4 = "forall x exists y : (x or y) and (-x or y)"
    res4 = auto_convert(q4)
    assert res4.success is True
    out4 = depqbf.solve(res4.qdimacs)
    assert out4.result == SolveResult.TRUE

    # 5. Raw DIMACS clauses without headers
    q5 = "1 2 0\n-1 -2 0\n"
    res5 = auto_convert(q5)
    assert res5.success is True
    out5 = depqbf.solve(res5.qdimacs)
    assert out5.result == SolveResult.TRUE

