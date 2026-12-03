# QBF Intelligence Platform — Authoritative Workflow

## 🔄 The 10-Step Execution Pipeline

```
                    QBF Input
                        ↓
                Analyze QBF (17 Features)
                        ↓
              Predict Difficulty (EASY/MEDIUM/HARD)
                        ↓
             Select Suitable Solver (Portfolio)
                        ↓
                Execute Solver (Process Isolation)
                        ↓
           TRUE / FALSE / UNKNOWN / ERROR
                        ↓
            Generate Certificate (Proof Trace / Model)
                        ↓
             Verify Certificate (Independent Checker)
                        ↓
             ┌──────────┴───────────┐
             ↓                      ↓
           VALID             INVALID / MISSING
             ↓                      ↓
          ACCEPT             UNVERIFIED / REJECT
```

## ⚖ Conceptual Separation of Logic

1. **Solver Execution != Formal Acceptance**: A solver returning `TRUE` or `FALSE` is an empirical run, not proof.
2. **Difficulty Prediction is an Estimate**: Machine learning classifications are XAI heuristics, not formal complexity upper bounds.
3. **Independent Certificate Checker**: Certificate verification validates assignment matrices and proof steps independently of the solver binary.
4. **Final Decision Matrix**:
   - `TRUE`/`FALSE` + `VALID` Certificate → `ACCEPT`
   - `TRUE`/`FALSE` + `INVALID` Certificate → `REJECT`
   - `TRUE`/`FALSE` + `MISSING`/`NOT_SUPPORTED` → `UNVERIFIED`
