# QBF Intelligence Platform — Project Overview

## 🎯 Executive Summary
The **QBF Intelligence Platform** is a research-grade, full-stack computational platform for Quantified Boolean Formula (QBF) solving, structural analysis, ML-assisted difficulty prediction, intelligent solver portfolio routing, and formal proof certificate verification.

## 🏛 Core System Modules
1. **Multi-Modal Input Transformation**: Converts QDIMACS, Natural Language logic, Numerical Subset-Sum, and Structured Logic/LaTeX into standardized QDIMACS CNF formulas.
2. **QBF Structural Analysis**: Extracts a 17-dimensional topological feature vector from formula prefixes and matrices.
3. **ML Difficulty Prediction**: Combines transparent rule-based heuristics with trained Decision Tree and Random Forest classifiers to estimate formula hardness (EASY, MEDIUM, HARD).
4. **Intelligent Solver Portfolio**: Dynamically ranks and dispatches formulas to optimal solver adapters (Baseline, DepQBF, CAQE, CADET).
5. **Formal Proof & Certificate Verification**: Independently validates solver-generated proof artifacts (Skolem/Herbrand functions, assignment traces) without trusting self-reported solver outputs.
6. **Provenance & Reproducibility**: Tracks full pipeline execution steps and relational schema history in a PostgreSQL / SQLite database.
