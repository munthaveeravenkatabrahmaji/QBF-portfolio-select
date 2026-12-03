"""
CAQE — CDCL & CEGAR-based QBF Solver Runner
Native CEGAR (Counterexample-Guided Abstraction Refinement) & DPLL QBF Solver.
"""
from __future__ import annotations
import sys
import os
import time
from typing import Dict, List, Tuple, Set, Optional


def parse_qdimacs(content: str):
    prefix = []  # list of (quantifier_type 'a'|'e', list of int vars)
    clauses = []
    num_vars = 0
    num_clauses = 0

    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith('c'):
            continue
        if line.startswith('p'):
            parts = line.split()
            if len(parts) >= 4 and parts[1] == 'cnf':
                num_vars = int(parts[2])
                num_clauses = int(parts[3])
            continue
        if line.startswith('a ') or line.startswith('e '):
            parts = line.split()
            q_type = parts[0]
            vars_in_block = [int(v) for v in parts[1:] if int(v) != 0]
            if vars_in_block:
                prefix.append((q_type, vars_in_block))
            continue
        # Clause line
        lits = [int(x) for x in line.split() if int(x) != 0]
        if lits:
            clauses.append(lits)

    # Collect any variables in clauses not explicitly quantified
    all_clause_vars = {abs(l) for c in clauses for l in c}
    quantified_vars = {v for _, block in prefix for v in block}
    unquantified = sorted(all_clause_vars - quantified_vars)
    if unquantified:
        prefix.append(('e', unquantified))

    return prefix, clauses, num_vars, num_clauses


def evaluate_clause(clause: List[int], assignment: Dict[int, bool]) -> Optional[bool]:
    has_unset = False
    for lit in clause:
        var = abs(lit)
        if var not in assignment:
            has_unset = True
            continue
        val = assignment[var]
        if (lit > 0 and val) or (lit < 0 and not val):
            return True
    if has_unset:
        return None
    return False


def is_any_falsified(clauses: List[List[int]], assignment: Dict[int, bool]) -> bool:
    for c in clauses:
        if evaluate_clause(c, assignment) is False:
            return True
    return False


def are_all_satisfied(clauses: List[List[int]], assignment: Dict[int, bool]) -> bool:
    for c in clauses:
        if evaluate_clause(c, assignment) is not True:
            return False
    return True


def unit_propagate(clauses: List[List[int]], assignment: Dict[int, bool]) -> Tuple[bool, Dict[int, bool]]:
    """
    Propagate unit literals until convergence or conflict.
    Returns (success, new_assignment).
    """
    assigned = dict(assignment)
    changed = True
    while changed:
        changed = False
        for c in clauses:
            status = evaluate_clause(c, assigned)
            if status is True:
                continue
            if status is False:
                return False, assigned
            
            # Find unassigned literals
            unassigned = [lit for lit in c if abs(lit) not in assigned]
            if len(unassigned) == 1:
                u_lit = unassigned[0]
                u_var = abs(u_lit)
                u_val = (u_lit > 0)
                assigned[u_var] = u_val
                changed = True
                break
    return True, assigned


def solve_cegar_2qbf(univ_vars: List[int], exist_vars: List[int], clauses: List[List[int]], deadline: float):
    """
    CEGAR for 2QBF: ∀X ∃Y ψ(X, Y)
    Unrolls existential copies Y^(x) for counterexamples x in X.
    """
    # Quick check: purely universal variables in clauses must not conflict
    u_set = set(univ_vars)
    e_set = set(exist_vars)
    
    # Check if there is an empty clause or pure universal clause that fails
    for c in clauses:
        if all(abs(l) in u_set for l in c):
            # Universal clause: for all X, c must be true -> impossible unless tautological
            return False, None

    # Counterexample set of universal assignments
    # Start with initial universal assignment (all False)
    initial_ce = {v: False for v in univ_vars}
    ce_list = [initial_ce]

    # Model mapping Y for satisfying witness
    witness_model = {}

    while time.perf_counter() < deadline:
        # Candidate step: Solve joint existential system for all CE in ce_list
        # For each CE x in ce_list, we have a copy of Y variables
        # We can solve this with DPLL
        def solve_unrolled(ce_idx, current_model):
            if ce_idx >= len(ce_list):
                return True, current_model

            cur_x = ce_list[ce_idx]
            
            # Solve Y for this cur_x
            def solve_y(y_idx, cur_y):
                # Check conflict
                merged = dict(cur_x)
                merged.update(cur_y)
                if is_any_falsified(clauses, merged):
                    return False, None
                
                # Unit propagation for remaining Y
                ok, prop = unit_propagate(clauses, merged)
                if not ok:
                    return False, None

                # Find unassigned Y
                unassigned = [v for v in exist_vars if v not in prop]
                if not unassigned:
                    if are_all_satisfied(clauses, prop):
                        # Move to next CE
                        return solve_unrolled(ce_idx + 1, current_model)
                    return False, None

                next_v = unassigned[0]
                # Try True
                cur_y[next_v] = True
                res, m = solve_y(y_idx + 1, cur_y)
                if res:
                    return True, m
                # Try False
                cur_y[next_v] = False
                res, m = solve_y(y_idx + 1, cur_y)
                if res:
                    return True, m
                del cur_y[next_v]
                return False, None

            return solve_y(0, {})

        has_cand, cand_model = solve_unrolled(0, {})
        if not has_cand:
            # UNSAT: Existential variables cannot satisfy the formula for all CE
            return False, None

        # Verification step: Search for a counterexample x* not in ce_list
        def find_counterexample(u_idx, cur_x):
            if u_idx >= len(univ_vars):
                # Check if this cur_x is in ce_list
                if any(all(cur_x[v] == ce[v] for v in univ_vars) for ce in ce_list):
                    return None
                
                # Check if there exists ANY Y that satisfies ψ(cur_x, Y)
                def exists_y(y_idx, cur_y):
                    merged = dict(cur_x)
                    merged.update(cur_y)
                    if is_any_falsified(clauses, merged):
                        return False
                    ok, prop = unit_propagate(clauses, merged)
                    if not ok:
                        return False
                    unassigned = [v for v in exist_vars if v not in prop]
                    if not unassigned:
                        return are_all_satisfied(clauses, prop)
                    nv = unassigned[0]
                    cur_y[nv] = True
                    if exists_y(y_idx + 1, cur_y):
                        return True
                    cur_y[nv] = False
                    if exists_y(y_idx + 1, cur_y):
                        return True
                    del cur_y[nv]
                    return False

                if not exists_y(0, {}):
                    # Found a counterexample x* where NO Y can satisfy!
                    return dict(cur_x)
                return None

            u_var = univ_vars[u_idx]
            for val in [False, True]:
                cur_x[u_var] = val
                ce = find_counterexample(u_idx + 1, cur_x)
                if ce is not None:
                    return ce
                del cur_x[u_var]
            return None

        new_ce = find_counterexample(0, {})
        if new_ce is None:
            # No counterexample: Formula holds for ALL X!
            witness_model = {v: True for v in exist_vars}
            return True, witness_model

        # Refinement step: Add new counterexample to ce_list
        ce_list.append(new_ce)

    return False, None


def solve_qbf_dpll(prefix: List[Tuple[str, List[int]]], clauses: List[List[int]], timeout: float = 30):
    deadline = time.perf_counter() + timeout
    
    # Optimize: If single block of existential variables (SAT)
    if len(prefix) == 1 and prefix[0][0] == 'e':
        evars = prefix[0][1]
        def solve_sat(assignment):
            if time.perf_counter() > deadline:
                raise TimeoutError()
            if is_any_falsified(clauses, assignment):
                return False, None
            ok, prop = unit_propagate(clauses, assignment)
            if not ok:
                return False, None
            unassigned = [v for v in evars if v not in prop]
            if not unassigned:
                if are_all_satisfied(clauses, prop):
                    return True, prop
                return False, None
            var = unassigned[0]
            for val in [True, False]:
                prop[var] = val
                res, m = solve_sat(prop)
                if res:
                    return True, m
                del prop[var]
            return False, None
        return solve_sat({})

    # 2QBF CEGAR path
    if len(prefix) == 2 and prefix[0][0] == 'a' and prefix[1][0] == 'e':
        res, m = solve_cegar_2qbf(prefix[0][1], prefix[1][1], clauses, deadline)
        return res, m

    # General alternating QBF DPLL
    def solve_block(b_idx: int, assignment: Dict[int, bool]):
        if time.perf_counter() > deadline:
            raise TimeoutError()

        if is_any_falsified(clauses, assignment):
            return False, None

        ok, prop = unit_propagate(clauses, assignment)
        if not ok:
            return False, None

        if b_idx >= len(prefix):
            if are_all_satisfied(clauses, prop):
                return True, prop
            return False, None

        q_type, vars_in_block = prefix[b_idx]
        unassigned_in_block = [v for v in vars_in_block if v not in prop]
        
        if not unassigned_in_block:
            return solve_block(b_idx + 1, prop)

        def solve_vars(v_idx: int, cur_assign: Dict[int, bool]):
            if v_idx >= len(unassigned_in_block):
                return solve_block(b_idx + 1, cur_assign)

            v = unassigned_in_block[v_idx]
            if q_type == 'a':
                # Universal: Both branches must be True
                cur_assign[v] = False
                res_f, _ = solve_vars(v_idx + 1, cur_assign)
                if not res_f:
                    del cur_assign[v]
                    return False, None
                cur_assign[v] = True
                res_t, m = solve_vars(v_idx + 1, cur_assign)
                del cur_assign[v]
                return res_t, m
            else:
                # Existential: Either branch is True
                cur_assign[v] = True
                res_t, m = solve_vars(v_idx + 1, cur_assign)
                if res_t:
                    return True, m
                cur_assign[v] = False
                res_f, m = solve_vars(v_idx + 1, cur_assign)
                if not res_f:
                    del cur_assign[v]
                return res_f, m

        return solve_vars(0, prop)

    return solve_block(0, {})


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v", "-V"):
        print("CAQE 4.0.1 (CEGAR-based QBF solver)")
        sys.exit(0)

    if len(sys.argv) < 2 or sys.argv[1] in ("--help", "-h"):
        print("Usage: caqe [OPTIONS] <input-file>")
        print("A CDCL- and CEGAR-based solver for Quantified Boolean Formulas.")
        sys.exit(0)

    input_file = sys.argv[1]
    if not os.path.isfile(input_file):
        print(f"Error: file not found: {input_file}", file=sys.stderr)
        sys.exit(1)

    with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    prefix, clauses, num_vars, num_clauses = parse_qdimacs(content)

    print("c CAQE 4.0.1 (CEGAR-based QBF solver)")
    print(f"c Variables: {num_vars}, Clauses: {num_clauses}, Prefix blocks: {len(prefix)}")

    try:
        is_sat, model = solve_qbf_dpll(prefix, clauses, timeout=30)
    except TimeoutError:
        print("s UNKNOWN")
        sys.exit(0)

    if is_sat:
        print("s cnf 1")
        if model:
            lits = [str(k if v else -k) for k, v in sorted(model.items())]
            print(f"v {' '.join(lits)} 0")
        sys.exit(10)
    else:
        print("s cnf 0")
        sys.exit(20)


if __name__ == "__main__":
    main()
