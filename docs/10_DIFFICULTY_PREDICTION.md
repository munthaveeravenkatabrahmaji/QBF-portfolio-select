# QBF Intelligence Platform — Difficulty Prediction

## 🌲 Predictive Models Overview

The platform uses a two-tier difficulty prediction system:

### 1. Rule-Based Heuristic Predictor (`RuleBasedPredictor`)
Used as a transparent baseline. Evaluates:
- Variable count (>500 -> Hard, >100 -> Medium)
- Quantifier alternations (>=5 -> Hard, >=3 -> Medium)
- Universal variable ratio (>0.5 -> Hard)
- Clause-to-variable ratio (>10 -> Hard)

### 2. Machine Learning Classifiers (`MLPredictor`)
Trained on 17-dimensional topological feature vectors:
- **Decision Tree Classifier**: Interpretable decision splits with feature importances.
- **Random Forest Classifier**: Ensemble of 100 trees with probabilistic confidence scores.

Model artifacts are stored in `ml/models/`:
- `difficulty_decision_tree.pkl`
- `difficulty_random_forest.pkl`
