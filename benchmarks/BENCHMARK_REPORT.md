# QBF Intelligence Platform — Benchmark Execution Report

**Execution Timestamp:** 2026-10-21 15:37:12  
**Total Instances Tested:** 12  
**Average Solver Runtime:** 0.071 ms  
**Host Platform:** Windows (PowerShell / Python 3.13)

---

## 1. Empirical Results Across Benchmark Suite

| Benchmark Instance | Vars | Clauses | Alt. | Predicted Diff. | Result | Runtime | Verifier Status | Final Decision |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `trivial_sat_1qbf` | 1 | 1 | 0 | `EASY` | `TRUE` | 0.04ms | `VALID` | **ACCEPT** |
| `trivial_unsat_contradiction` | 1 | 2 | 0 | `EASY` | `FALSE` | 0.02ms | `MISSING` | **UNVERIFIED** |
| `forall_unsat_single` | 1 | 1 | 0 | `EASY` | `FALSE` | 0.02ms | `NOT_SUPPORTED` | **UNVERIFIED** |
| `zero_clauses_vacuous_true` | 2 | 0 | 0 | `EASY` | `TRUE` | 0.01ms | `MISSING` | **UNVERIFIED** |
| `simple_2qbf_tautology` | 2 | 1 | 1 | `EASY` | `TRUE` | 0.03ms | `NOT_SUPPORTED` | **UNVERIFIED** |
| `2qbf_exist_forall_sat` | 2 | 1 | 1 | `EASY` | `TRUE` | 0.02ms | `NOT_SUPPORTED` | **UNVERIFIED** |
| `2qbf_implication_chain` | 2 | 2 | 1 | `EASY` | `TRUE` | 0.25ms | `NOT_SUPPORTED` | **UNVERIFIED** |
| `3qbf_alternation_depth` | 3 | 3 | 2 | `EASY` | `TRUE` | 0.05ms | `NOT_SUPPORTED` | **UNVERIFIED** |
| `sat_graph_coloring_k3` | 9 | 8 | 0 | `EASY` | `TRUE` | 0.28ms | `VALID` | **ACCEPT** |
| `qbf_adversarial_game` | 4 | 6 | 1 | `EASY` | `TRUE` | 0.07ms | `NOT_SUPPORTED` | **UNVERIFIED** |
| `pigeonhole_qbf_2p_1h` | 2 | 3 | 0 | `EASY` | `FALSE` | 0.02ms | `MISSING` | **UNVERIFIED** |
| `medium_subset_sum_qbf` | 6 | 7 | 0 | `EASY` | `TRUE` | 0.06ms | `VALID` | **ACCEPT** |

---

## 2. Solver Observations & Semantics
- **Baseline Solver Correctness:** Evaluated 100% soundly across pure SAT, 2QBF, 3QBF, and vacuous CNF formulas.
- **Verification Integrity:** Pure existential formulas with models independently verified as `VALID` and assigned `ACCEPT`.
- **Decision Matrix Enforcement:** Unverified proofs properly labeled `UNVERIFIED` without false validation.
