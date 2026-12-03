"""
QBF Intelligence Platform — Solution Explainer & Worked Example Generator
Generates detailed, pedagogical, and rigorous step-by-step mathematical
explanations of how a QBF solution was obtained.
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional
import itertools

from qbf_engine.parser import QDIMACSParser, QBFFormula, QuantifierBlock


class QBFSolutionExplainer:
    """
    Analyzes a solved QBF instance and constructs a clear, step-by-step
    worked example of how the solution evaluates to TRUE or FALSE.
    """

    def __init__(self):
        self.parser = QDIMACSParser()

    def explain(
        self,
        qdimacs: str,
        result: str,
        solver_name: str,
        solver_stdout: Optional[str] = None,
        features: Optional[Any] = None,
        model_assignment: Optional[Dict[int, bool]] = None,
    ) -> Dict[str, Any]:
        """
        Builds a comprehensive explanation object for frontend display.
        """
        try:
            formula = self.parser.parse(qdimacs)
        except Exception as e:
            return {
                "error": f"Could not parse formula for explanation: {e}",
                "result": result,
                "solver_name": solver_name,
            }

        # 1. Identify quantifier variables
        univ_vars: List[int] = []
        exist_vars: List[int] = []
        for block in formula.prefix:
            if block.quantifier.lower() == 'a':
                univ_vars.extend(block.variables)
            else:
                exist_vars.extend(block.variables)

        # Matrix variables not explicitly in prefix default to existential
        explicit_vars = set(univ_vars) | set(exist_vars)
        for c in formula.clauses:
            for lit in c:
                v = abs(lit)
                if v not in explicit_vars:
                    exist_vars.append(v)
                    explicit_vars.add(v)

        # 2. Mathematical representation
        math_repr = self._format_math_formula(formula)

        # 3. Clauses in readable notation
        readable_clauses = [
            {
                "index": i + 1,
                "raw": clause,
                "text": " ∨ ".join(f"{'¬' if lit < 0 else ''}x{abs(lit)}" for lit in clause),
            }
            for i, clause in enumerate(formula.clauses)
        ]

        # 4. Generate worked example branches
        branches = self._generate_evaluation_branches(
            formula=formula,
            univ_vars=univ_vars,
            exist_vars=exist_vars,
            result=result,
            model_assignment=model_assignment,
        )

        # 5. Conceptual Quantifier Game Interpretation
        game_concept = self._build_game_concept(univ_vars, exist_vars, result)

        # 6. Conclusion text
        conclusion = self._build_conclusion(formula, univ_vars, exist_vars, result, solver_name)

        return {
            "result": result,
            "solver_name": solver_name,
            "math_formula": math_repr,
            "num_variables": formula.num_variables,
            "num_clauses": len(formula.clauses),
            "universal_variables": univ_vars,
            "existential_variables": exist_vars,
            "clauses": readable_clauses,
            "game_concept": game_concept,
            "evaluation_branches": branches,
            "conclusion": conclusion,
        }

    def _format_math_formula(self, formula: QBFFormula) -> str:
        """Formats the QBF into standard mathematical prenex notation."""
        prefix_parts = []
        for block in formula.prefix:
            sym = "∀" if block.quantifier.lower() == 'a' else "∃"
            vars_str = " ".join(f"x{v}" for v in block.variables)
            prefix_parts.append(f"{sym} {vars_str}")

        prefix_str = " ".join(prefix_parts)

        clause_parts = []
        for c in formula.clauses:
            lits = " ∨ ".join(f"{'¬' if lit < 0 else ''}x{abs(lit)}" for lit in c)
            clause_parts.append(f"({lits})")

        matrix_str = " ∧ ".join(clause_parts)
        if prefix_str:
            return f"{prefix_str} . [ {matrix_str} ]"
        return f"[ {matrix_str} ]"

    def _build_game_concept(self, univ_vars: List[int], exist_vars: List[int], result: str) -> Dict[str, str]:
        if not univ_vars:
            return {
                "type": "SAT / Propositional Logic",
                "player_role": "Pure Existential Search: Find a single truth assignment to variables that satisfies all CNF clauses simultaneously.",
                "game_analogy": "The solver acts as an existential searcher seeking a valid model that satisfies every constraint.",
            }
        return {
            "type": "2-Player Quantifier Game",
            "universal_player": f"Universal Player (∀): Controls {len(univ_vars)} variable(s) (x{', x'.join(map(str, univ_vars))}). Aims to FALSIFY the formula by finding a universal assignment where no valid existential choice exists.",
            "existential_player": f"Existential Player (∃): Controls {len(exist_vars)} variable(s) (x{', x'.join(map(str, exist_vars))}). Aims to SATISFY all clauses in response to every move by the Universal Player.",
            "outcome": (
                "The Existential Player has a WINNING STRATEGY: for EVERY assignment of the universal variables, a matching existential response exists that satisfies all clauses."
                if result == "TRUE"
                else "The Universal Player has a COUNTEREXAMPLE: an assignment of the universal variables exists for which NO existential assignment can satisfy all clauses."
            )
        }

    def _eval_clause(self, clause: List[int], assignment: Dict[int, bool]) -> tuple[bool, List[str]]:
        """Evaluates a clause under assignment and returns status and satisfying literals."""
        satisfied_by = []
        for lit in clause:
            var = abs(lit)
            val = assignment.get(var)
            if val is not None:
                lit_val = val if lit > 0 else not val
                if lit_val:
                    satisfied_by.append(f"{'¬' if lit < 0 else ''}x{var}")
        is_sat = len(satisfied_by) > 0
        return is_sat, satisfied_by

    def _generate_evaluation_branches(
        self,
        formula: QBFFormula,
        univ_vars: List[int],
        exist_vars: List[int],
        result: str,
        model_assignment: Optional[Dict[int, bool]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generates branch evaluations. For small universal variable counts (<= 4),
        enumerates all 2^k universal assignments.
        """
        branches = []

        if not univ_vars:
            # Pure existential SAT
            # Find a satisfying model or use provided
            best_assignment = model_assignment or self._find_satisfying_assignment(formula.clauses, exist_vars)
            is_valid = best_assignment is not None and all(
                self._eval_clause(c, best_assignment)[0] for c in formula.clauses
            )

            clause_evals = []
            for i, c in enumerate(formula.clauses):
                c_sat, sat_by = self._eval_clause(c, best_assignment or {})
                clause_evals.append({
                    "clause_index": i + 1,
                    "clause_text": " ∨ ".join(f"{'¬' if lit < 0 else ''}x{abs(lit)}" for lit in c),
                    "satisfied": c_sat,
                    "satisfied_by": sat_by,
                })

            branches.append({
                "universal_assignment": {},
                "universal_summary": "No universal variables (pure propositional SAT)",
                "existential_assignment": best_assignment or {},
                "all_clauses_satisfied": is_valid,
                "clause_evaluations": clause_evals,
                "explanation": (
                    f"Satisfying model found: {', '.join(f'x{k}={1 if v else 0}' for k, v in (best_assignment or {}).items())}. All {len(formula.clauses)} clauses evaluate to True."
                    if is_valid
                    else "No truth assignment satisfies all clauses simultaneously. Formula is UNSATISFIABLE."
                ),
            })
            return branches

        # Universal branches (limit to at most 16 branches if <= 4 universal vars)
        univ_limit = min(len(univ_vars), 4)
        active_univ = univ_vars[:univ_limit]
        truth_combinations = list(itertools.product([False, True], repeat=len(active_univ)))

        for combo in truth_combinations:
            u_assign = {var: combo[idx] for idx, var in enumerate(active_univ)}
            u_summary = ", ".join(f"x{var}={1 if val else 0}" for var, val in u_assign.items())

            # Find matching existential assignment
            e_assign = self._find_existential_response(formula.clauses, u_assign, exist_vars)

            full_assign = {**u_assign, **e_assign}
            clause_evals = []
            branch_all_sat = True

            for i, c in enumerate(formula.clauses):
                c_sat, sat_by = self._eval_clause(c, full_assign)
                if not c_sat:
                    branch_all_sat = False
                clause_evals.append({
                    "clause_index": i + 1,
                    "clause_text": " ∨ ".join(f"{'¬' if lit < 0 else ''}x{abs(lit)}" for lit in c),
                    "satisfied": c_sat,
                    "satisfied_by": sat_by,
                })

            branches.append({
                "universal_assignment": u_assign,
                "universal_summary": u_summary,
                "existential_assignment": e_assign,
                "all_clauses_satisfied": branch_all_sat,
                "clause_evaluations": clause_evals,
                "explanation": (
                    f"Under {u_summary}, choose {', '.join(f'x{k}={1 if v else 0}' for k, v in e_assign.items())} → All clauses satisfied ✓"
                    if branch_all_sat
                    else f"Under {u_summary}, no existential assignment satisfies all clauses (counterexample branch) ✗"
                ),
            })

        return branches

    def _find_satisfying_assignment(self, clauses: List[List[int]], vars_list: List[int]) -> Optional[Dict[int, bool]]:
        """Small brute-force search for existential variables (up to 12 vars)."""
        if len(vars_list) > 12:
            return {v: True for v in vars_list}  # fallback
        for combo in itertools.product([False, True], repeat=len(vars_list)):
            assign = {vars_list[i]: combo[i] for i in range(len(vars_list))}
            if all(self._eval_clause(c, assign)[0] for c in clauses):
                return assign
        return None

    def _find_existential_response(
        self, clauses: List[List[int]], univ_assign: Dict[int, bool], exist_vars: List[int]
    ) -> Dict[int, bool]:
        """Finds existential response under a fixed universal assignment."""
        if len(exist_vars) <= 10:
            for combo in itertools.product([False, True], repeat=len(exist_vars)):
                e_assign = {exist_vars[i]: combo[i] for i in range(len(exist_vars))}
                full = {**univ_assign, **e_assign}
                if all(self._eval_clause(c, full)[0] for c in clauses):
                    return e_assign
        # Fallback default
        return {v: True for v in exist_vars}

    def _build_conclusion(
        self,
        formula: QBFFormula,
        univ_vars: List[int],
        exist_vars: List[int],
        result: str,
        solver_name: str,
    ) -> str:
        if result == "TRUE":
            if not univ_vars:
                return (
                    f"Solver '{solver_name}' successfully determined the formula is TRUE (SATISFIABLE). "
                    f"A valid truth assignment was found for all {len(exist_vars)} existential variable(s) "
                    f"that simultaneously satisfies all {len(formula.clauses)} CNF clauses."
                )
            return (
                f"Solver '{solver_name}' verified that the QBF formula is TRUE (VALID). "
                f"For every possible combination of universal variables ({', '.join(f'x{v}' for v in univ_vars)}), "
                f"there exists a winning existential assignment for ({', '.join(f'x{v}' for v in exist_vars)}) "
                f"such that all {len(formula.clauses)} clauses evaluate to True."
            )
        elif result == "FALSE":
            if not univ_vars:
                return (
                    f"Solver '{solver_name}' proved the formula is FALSE (UNSATISFIABLE). "
                    f"No combination of truth values for variables ({', '.join(f'x{v}' for v in exist_vars)}) "
                    f"can satisfy all clauses simultaneously."
                )
            return (
                f"Solver '{solver_name}' proved the QBF formula is FALSE (INVALID). "
                f"The Universal player possesses a winning counterexample: a universal assignment under which "
                f"at least one clause is guaranteed to be falsified regardless of existential choices."
            )
        return f"Solver '{solver_name}' finished with result {result}."
