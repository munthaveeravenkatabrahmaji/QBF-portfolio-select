# QBF Intelligence Platform — System Architecture

## 🏗 High-Level Architecture

```
                               ┌─────────────────────────────┐
                               │     React 18 + Vite SPA     │
                               │  (TanStack Query + Axios)   │
                               └──────────────┬──────────────┘
                                              │ REST API (JSON)
                                              ▼
                               ┌─────────────────────────────┐
                               │    FastAPI Application      │
                               │      (Uvicorn / ASGI)       │
                               └──────────────┬──────────────┘
                                              │
         ┌────────────────────────────────────┼────────────────────────────────────┐
         ▼                                    ▼                                    ▼
┌─────────────────┐                  ┌─────────────────┐                  ┌─────────────────┐
│   QBF Engine    │                  │   ML Engine     │                  │  Solver Adapters│
│ Parser/Converter│                  │DecisionTree/RF  │                  │DepQBF/CAQE/CADET│
└────────┬────────┘                  └────────┬────────┘                  └────────┬────────┘
         │                                    │                                    │
         └────────────────────────────────────┼────────────────────────────────────┘
                                              │ ORM (SQLAlchemy 2.0)
                                              ▼
                               ┌─────────────────────────────┐
                               │    PostgreSQL / SQLite      │
                               │    (16 Relational Tables)   │
                               └─────────────────────────────┘
```

## 📦 Layer Descriptions

### 1. Frontend Layer
- Framework: React 18, Vite, React Router v6.
- Styling: Custom Vanilla CSS tokenized design system (dark mode, glassmorphism).
- State Management: TanStack React Query v5 for asynchronous API cache management.

### 2. Backend Layer
- Framework: Python 3.10+ with FastAPI.
- ORM: SQLAlchemy 2.0 with PostgreSQL native driver (`psycopg2-binary`/`pg8000`) and SQLite fallback.
- Auth: Salty bcrypt password hashing and JWT token authorization.

### 3. Core Engine Layer (`qbf_engine/`)
- Parser: Custom zero-dependency QDIMACS parser.
- Feature Extractor: Computes 17 topological and syntactic formula metrics.
- Converters: Natural Language pattern matcher, Subset-Sum numerical reducer, Structured LaTeX converter.

### 4. Machine Learning Inference (`ml/`)
- Inference Service: Combines rule-based heuristics with pickled scikit-learn models (`difficulty_decision_tree.pkl`, `difficulty_random_forest.pkl`).
- Portfolio Selector: Dynamic score-based algorithm selection based on structural feature rules.

### 5. Solver Layer (`solvers/`)
- Baseline Adapter: Pure Python recursive exhaustive QBF solver.
- External Adapters: Subprocess adapters for DepQBF, CAQE, and CADET binaries.
