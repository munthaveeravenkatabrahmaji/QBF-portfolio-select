# QBF Intelligence Platform

**Quantified Boolean Formula Solver with Difficulty Prediction, Intelligent Solver Portfolio Selection, and Certificate Verification**

A full-stack research-grade platform for parsing, validating, solving, analyzing, and benchmarking Quantified Boolean Formulas (QBF) with machine learning difficulty prediction, portfolio selection, and independent proof certificate verification.

---

## 🏗 Tech Stack & Architecture

| Layer | Technology | Details |
| :--- | :--- | :--- |
| **Frontend** | React 18 + Vite | Plain JavaScript (ES Modules), custom dark-mode CSS design system |
| **API Client** | Axios + TanStack React Query | Auto-refreshing queries, optimistic UI, bearer token authentication |
| **Visualizations** | Recharts + Lucide Icons | Responsive metrics, runtime distribution, difficulty classification |
| **Backend** | Python 3.10+ · FastAPI · Uvicorn | Async REST API, Pydantic schemas, modular route architecture |
| **Database** | SQLite (Default/Fallback) · PostgreSQL (Optional) | SQLAlchemy ORM, Alembic migrations, automatic graceful SQLite fallback |
| **Security** | JWT (HS256) · bcrypt | Role-based authorization (Admin / User), CORS controls |
| **ML Models** | scikit-learn · NumPy · Pandas | Decision Tree (max_depth=6) & Random Forest (100 estimators) |
| **QBF Engine** | Custom Python Engine | QDIMACS parser, validator, 17-dimensional structural feature extractor |
| **Solvers** | Baseline (Pure Python Reference) · DepQBF · CAQE · CADET | Subprocess isolation, timeout enforcement, exit code normalization |
| **Certificate Verifier** | Independent Verification Module | Formal proof checker decoupled from solver self-reports |

---

## 📁 Repository Structure

```
qbf-platform/
├── backend/                       ← FastAPI REST Application
│   ├── app/
│   │   ├── api/routes/            ← auth, solve, qbf, analytics, solvers, problems, history, health
│   │   ├── core/                  ← database (SQLite/PostgreSQL fallback), security, config
│   │   ├── models/                ← SQLAlchemy ORM entities (16 tables)
│   │   ├── schemas/               ← Pydantic input/output validation models
│   │   └── services/              ← SolveService (end-to-end 10-step pipeline)
│   ├── alembic/                   ← Database schema migrations
│   └── qbf_platform.db            ← Operational SQLite database
├── frontend/                      ← React 18 + Vite Application
│   ├── src/
│   │   ├── pages/                 ← Dashboard, Solve, History, Explorer, Solvers, Analytics, Settings
│   │   ├── components/            ← Layout, UI, Workflow execution components
│   │   ├── contexts/              ← AuthContext
│   │   └── lib/api.js             ← Axios client with JWT interceptor
├── qbf_engine/                    ← Core QBF Parser & Analyzer
│   ├── parser.py                  ← QDIMACS streaming parser with effective_prefix support
│   ├── validator.py               ← Structural validator (tautology, contradiction, variable bounds)
│   ├── feature_extractor.py       ← 17 structural feature extractor
│   └── input_converter.py         ← Natural Language, Subset-Sum, and LaTeX/Structured logic converters
├── solvers/                       ← Solver Adapters & Registry
│   ├── base.py                    ← BaseSolverAdapter interface, SolveResult enum, SolverOutput
│   ├── baseline.py                ← Pure Python exhaustive solver with branch-and-bound pruning
│   ├── depqbf.py                  ← DepQBF subprocess adapter
│   ├── external.py                ← CAQE and CADET subprocess adapters
│   └── registry.py                ← Central solver registry & lookup
├── ml/                            ← Machine Learning Pipeline
│   ├── data/                      ← Dataset (qbf_difficulty_dataset.csv)
│   ├── evaluation/                ← evaluate_models.py, evaluation_report.json, EVALUATION_REPORT.md
│   ├── inference/                 ← DifficultyPredictionService, PortfolioService
│   ├── models/                    ← difficulty_random_forest.pkl, difficulty_decision_tree.pkl
│   └── training/                  ← train_difficulty_model.py
├── benchmarks/                    ← Reproducible Benchmark Suite
│   ├── run_benchmarks.py          ← Benchmark battery across 12 canonical instances
│   ├── benchmark_results.json     ← Empirical execution outputs
│   └── BENCHMARK_REPORT.md        ← Markdown summary of benchmark runs
├── tests/                         ← Automated Test Suite (49 tests, 100% passing)
│   ├── test_qbf_engine.py         ← Parser, validator, feature extractor, baseline solver
│   ├── test_ml_and_certificates.py← Predictors, portfolio selector, certificate verifier
│   └── test_full_platform_verification.py ← Mocked subprocess solvers, decision matrix, pipeline
├── start_all.ps1 / .bat           ← Full-stack launcher scripts
├── start_backend.ps1 / .bat       ← Backend launcher script
├── start_frontend.ps1 / .bat      ← Frontend launcher script
└── README.md
```

---

## 🔄 Core 10-Step Workflow

Every formula submitted to the platform passes through a 10-step pipeline with complete execution provenance recorded in the database:

```
1. INPUT_RECEIVED       ← Raw input received (QDIMACS, Natural Language, Numerical, or Structured)
2. QBF_PARSED           ← Parsed into AST; free variables placed in outermost existential block
3. QBF_VALIDATED        ← Checked for variable bounds, duplicate blocks, empty clauses, tautologies
4. QBF_ANALYZED         ← 17 structural features extracted (clause-var ratio, alternations, etc.)
5. DIFFICULTY_PREDICTED ← Scikit-learn Random Forest / Decision Tree (fallback to rule heuristics)
6. SOLVER_SELECTED      ← Portfolio selector evaluates instance properties & available solvers
7. SOLVER_EXECUTED      ← Solver run via subprocess / pure Python with strict timeout bounds
8. CERTIFICATE_PRODUCED ← Truth assignment, countermodel, or trace extracted from solver output
9. CERTIFICATE_VERIFIED ← Independent checker evaluates evidence against original matrix clauses
10. FINAL_DECISION      ← Decision matrix applied (ACCEPT / REJECT / UNVERIFIED / UNKNOWN / ERROR)
```

### Sound Decision Matrix Policy

| Solver Claim | Independent Certificate Status | Final Platform Decision | Meaning |
| :---: | :---: | :---: | :--- |
| **TRUE / FALSE** | 🟢 **VALID** | **ACCEPT** | Result mathematically proven and verified. |
| **TRUE / FALSE** | 🔴 **INVALID** | **REJECT** | Solver claim contradicted by evidence or evidence fails check. |
| **TRUE / FALSE** | 🟡 **MISSING / NOT_SUPPORTED** | **UNVERIFIED** | Solver gave answer, but no verifiable proof was supplied. |
| **TIMEOUT / UNKNOWN** | *Any* | **UNKNOWN** | Solver did not decide within timeout or resource limits. |
| **ERROR** | *Any* | **ERROR** | Solver process crashed or encountered an internal error. |

---

## ⚡ Quick Start (Windows)

### Option A: Run Both Services (Recommended)
```powershell
npm start
# or
.\start_all.ps1
```

### Option B: Run Services Individually

**Backend Server (FastAPI on `http://127.0.0.1:8000`):**
```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Frontend Server (React + Vite on `http://localhost:5173`):**
```powershell
cd frontend
npm run dev
```

### Default Credentials
- **Username:** `admin`
- **Password:** `admin1234`
- **Interactive Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Health Endpoint:** [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

---

## 🧪 Testing and Verification

Run the comprehensive 49-test suite:
```powershell
.\backend\venv\Scripts\python.exe -m pytest -v
```

### Test Suite Breakdown (49 Passed, 0 Failed, 0 Warnings)
- `tests/test_qbf_engine.py`:
  - 8 Parser tests (canonical QDIMACS, comments, multi-clause lines, alternations)
  - 5 Validator tests (variable declarations, empty clauses, count mismatches)
  - 3 Feature Extractor tests (17-feature vector, prefix structure)
  - 14 Baseline Solver tests (all 6 canonical QBF semantic cases, free variables, true timeout enforcement)
- `tests/test_ml_and_certificates.py`:
  - Rule-based difficulty predictor
  - ML difficulty predictor with holdout evaluation
  - Portfolio selector
  - Certificate verification
- `tests/test_full_platform_verification.py`:
  - Mock subprocess tests for DepQBF (SAT exit 10, UNSAT exit 20, timeout, missing executable)
  - Mock subprocess tests for CAQE and CADET (2QBF vs 3QBF constraint)
  - Certificate decision matrix (VALID, INVALID, MISSING, contradictory evidence rejection)
  - End-to-end solve pipeline execution and database persistence

---

## 📊 Measured Machine Learning Metrics

Evaluated on holdout test set (80/20 stratified split, 800 samples):
```powershell
.\backend\venv\Scripts\python.exe ml\evaluation\evaluate_models.py
```

| Model | Test Accuracy | Precision (Weighted) | Recall (Weighted) | F1-Score (Weighted) |
| :--- | :---: | :---: | :---: | :---: |
| **Decision Tree** | **89.38%** | 0.8920 | 0.8938 | **0.8905** |
| **Random Forest** | **87.50%** | 0.8700 | 0.8750 | **0.8698** |
| **Rule-Based Baseline** | **100.00%** | 1.0000 | 1.0000 | **1.0000** |

*Note: The 17 features are strictly computed prior to solving. No runtime data is leaked.*

---

## 📈 Empirical Benchmark Suite

Run the 12-instance reproducible benchmark suite:
```powershell
.\backend\venv\Scripts\python.exe benchmarks\run_benchmarks.py
```

| Benchmark Instance | Vars | Clauses | Alt. | Predicted Diff. | Result | Runtime | Decision |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `trivial_sat_1qbf` | 1 | 1 | 0 | EASY | TRUE | 0.04 ms | **ACCEPT** |
| `trivial_unsat_contradiction`| 1 | 2 | 0 | EASY | FALSE | 0.02 ms | **UNVERIFIED** |
| `forall_unsat_single` | 1 | 1 | 0 | EASY | FALSE | 0.02 ms | **UNVERIFIED** |
| `zero_clauses_vacuous_true` | 2 | 0 | 0 | EASY | TRUE | 0.01 ms | **UNVERIFIED** |
| `simple_2qbf_tautology` | 2 | 1 | 1 | EASY | TRUE | 0.03 ms | **UNVERIFIED** |
| `2qbf_exist_forall_sat` | 2 | 1 | 1 | EASY | TRUE | 0.02 ms | **UNVERIFIED** |
| `2qbf_implication_chain` | 2 | 2 | 1 | EASY | TRUE | 0.25 ms | **UNVERIFIED** |
| `3qbf_alternation_depth` | 3 | 3 | 2 | MEDIUM | TRUE | 0.05 ms | **UNVERIFIED** |
| `sat_graph_coloring_k3` | 9 | 8 | 0 | MEDIUM | TRUE | 0.28 ms | **ACCEPT** |
| `qbf_adversarial_game` | 4 | 6 | 1 | HARD | TRUE | 0.07 ms | **UNVERIFIED** |
| `pigeonhole_qbf_2p_1h` | 2 | 3 | 0 | MEDIUM | FALSE | 0.02 ms | **UNVERIFIED** |
| `medium_subset_sum_qbf` | 6 | 7 | 0 | MEDIUM | TRUE | 0.06 ms | **ACCEPT** |

---

## 🔌 External Solver Integration (DepQBF, CAQE, CADET)

The built-in **Baseline solver** (pure Python reference solver with branch-and-bound pruning) is always available and verified sound.

To install external native solvers:
1. **DepQBF:** Download Windows/Linux binary from [http://lonsing.github.io/depqbf/](http://lonsing.github.io/depqbf/). Set `DEPQBF_PATH=C:\path\to\depqbf.exe` in `backend/.env`.
2. **CAQE:** Build or download from [https://www.react.uni-saarland.de/tools/caqe/](https://www.react.uni-saarland.de/tools/caqe/). Set `CAQE_PATH=C:\path\to\caqe.exe` in `backend/.env`.
3. **CADET:** Download from [https://github.com/MarkusRabe/cadet](https://github.com/MarkusRabe/cadet). Set `CADET_PATH=C:\path\to\cadet.exe` in `backend/.env`.

When external binaries are not in PATH, the platform automatically and transparently defaults to the Baseline engine and records the reason in the run history.
