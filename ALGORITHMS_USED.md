# QBF Intelligence Platform: Algorithms Used

A comprehensive, mathematically rigorous guide to all computational, formal, and machine learning algorithms utilized across the **QBF Intelligence Platform**.

---

## Table of Contents

1. [Architectural Overview & End-to-End Pipeline](#1-architectural-overview--end-to-end-pipeline)
2. [Formal QBF Decision Procedures & Solver Algorithms](#2-formal-qbf-decision-procedures--solver-algorithms)
   - 2.1 [Quantified Conflict-Driven Clause Learning (QCDCL) — DepQBF](#21-quantified-conflict-driven-clause-learning-qcdcl--depqbf)
   - 2.2 [Counterexample-Guided Abstraction Refinement (CEGAR) — CAQE](#22-counterexample-guided-abstraction-refinement-cegar--caqe)
   - 2.3 [Incremental Determinization & Skolem Synthesis — CADET](#23-incremental-determinization--skolem-synthesis--cadet)
   - 2.4 [Recursive DPLL with Shannon Expansion — Baseline Solver](#24-recursive-dpll-with-shannon-expansion--baseline-solver)
3. [Structural Feature Extraction Algorithms](#3-structural-feature-extraction-algorithms)
   - 3.1 [28-Metric Graph & Quantifier Extractor](#31-28-metric-graph--quantifier-extractor)
   - 3.2 [Phase Transition & Complexity Indicators](#32-phase-transition--complexity-indicators)
4. [Machine Learning & Predictive Algorithms](#4-machine-learning--predictive-algorithms)
   - 4.1 [Supervised Difficulty Classification (Random Forest & Decision Tree)](#41-supervised-difficulty-classification-random-forest--decision-tree)
   - 4.2 [Hierarchical Heuristic Hardness Estimation](#42-hierarchical-heuristic-hardness-estimation)
   - 4.3 [Algorithm Selection & Dynamic Portfolio Ranking](#43-algorithm-selection--dynamic-portfolio-ranking)
5. [Input Translation & Problem Reduction Algorithms](#5-input-translation--problem-reduction-algorithms)
   - 5.1 [Natural Language Semantic Parsing & Tseitin CNF Transformation](#51-natural-language-semantic-parsing--tseitin-cnf-transformation)
   - 5.2 [Numerical Subset-Sum to QBF Reduction](#52-numerical-subset-sum-to-qbf-reduction)
   - 5.3 [Canonical QDIMACS AST Lexer & Parser](#53-canonical-qdimacs-ast-lexer--parser)
6. [Formal Proof & Certificate Verification Algorithms](#6-formal-proof--certificate-verification-algorithms)
   - 6.1 [Quantifier Game Semantics Evaluation Algorithm](#61-quantifier-game-semantics-evaluation-algorithm)
   - 6.2 [Independent Certificate Verification & Decision Matrix](#62-independent-certificate-verification--decision-matrix)
   - 6.3 [Cryptographic SHA-256 Audit Trail](#63-cryptographic-sha-256-audit-trail)
7. [AI Explanation & LLM Orchestration Algorithms](#7-ai-explanation--llm-orchestration-algorithms)
8. [Algorithmic Complexity & Benchmark Summary](#8-algorithmic-complexity--benchmark-summary)

---

## 1. Architectural Overview & End-to-End Pipeline

The platform evaluates Quantified Boolean Formulas $\Phi = Q_1 X_1 Q_2 X_2 \dots Q_k X_k \cdot \psi(X_1, \dots, X_k)$ (where $Q_i \in \{\forall, \exists\}$ and $\psi$ is a propositional formula in Conjunctive Normal Form) through an automated, auditable 9-step pipeline:

```
[Raw User Input] (Natural Language / Numerical / LaTeX / QDIMACS)
       │
       ▼
1. Input Normalization & Semantic Conversion (Tseitin / Reduction)
       │
       ▼
2. Canonical QDIMACS Lexing & AST Parsing
       │
       ▼
3. Well-Formedness & Quantifier Scope Validation
       │
       ▼
4. 28-Dimensional Structural Feature Extraction
       │
       ▼
5. ML Difficulty Prediction (EASY / MEDIUM / HARD)
       │
       ▼
6. Dynamic Algorithm Portfolio Scoring & Solver Dispatch
       │
       ▼
7. Solver Execution (QCDCL / CEGAR / Determinization / DPLL)
       │
       ▼
8. Proof Certificate Generation & Independent Proof Checking
       │
       ▼
9. Final Decision Determination (ACCEPT / REJECT / UNVERIFIED)
```

---

## 2. Formal QBF Decision Procedures & Solver Algorithms

### 2.1. Quantified Conflict-Driven Clause Learning (QCDCL) — DepQBF

Implemented in `solvers/depqbf.py` via the DepQBF engine. DepQBF lifts propositional CDCL into the PSPACE-complete quantified domain.

#### A. Quantifier Ordering and Scoping
Variables are partitioned into an ordered sequence of disjoint blocks $\Pi = B_1 B_2 \dots B_k$, where each block $B_i$ has quantifier type $q(B_i) \in \{\forall, \exists\}$. Decisions must respect the prefix order unless relaxed by dependency schemes.

#### B. Dependency Schemes ($D_{\text{std}}$ and Reflexive $D_Q$)
To avoid artificial search bottlenecks, DepQBF analyzes the bipartite variable-clause incidence graph:
- **Standard Dependency Scheme ($D_{\text{std}}$):** An existential variable $e$ depends on a universal variable $u$ ($u <_\Pi e$) if there exists a path between $e$ and $u$ in the clause connectivity graph that cannot be cut by variables occurring before $u$ in the prefix.
- If $(u, e) \notin D_{\text{std}}$, decisions on $e$ can be made independently of $u$, drastically pruning the search tree.

#### C. Q-Resolution ($\text{Q-Res}$)
Given two clauses $C_1 = (A \lor x)$ and $C_2 = (B \lor \neg x)$, where $x$ is an existential variable:
$$\text{Q-Res}(C_1, C_2) = (A \lor B)$$
Subject to:
1. $x$ must be existential ($q(x) = \exists$).
2. For any variable $y \in A$, $\neg y \notin B$ (no complementary pairs other than the pivot $x$).
3. **Universal Literal Reduction ($\forall$-Red):** If a clause contains a universal literal $u$ such that no existential literal $e$ in the clause satisfies $u <_\Pi e$ (or $(u, e) \in D$), $u$ is removed:
$$C \setminus \{u\} \quad \text{if } \forall e \in C \text{ with } q(e) = \exists: u \not< e$$

#### D. Two-Watched Literals for Clauses and Cubes
- **Watched Clauses (Existential Propagation):** Tracks two non-falsified literals. When all literals except one existential are falsified, a **Unit Clause** is triggered, forcing the existential literal to True.
- **Watched Cubes (Universal Propagation):** Symmetrically tracks dual solution cubes. When all literals except one universal are satisfied, a **Unit Cube** forces the universal literal to False.

#### E. QBVSIDS Heuristic Branching
Variables are selected dynamically using Quantified Variable State Independent Decaying Sum:
$$\text{Score}(v) = \text{Score}(v) \cdot \delta + \sum_{C \in \text{Conflicts}} \mathbb{I}(v \in C)$$
where $\delta \in [0.8, 0.95]$ is the decay factor. Decisions must satisfy:
$$\text{eligible}(v) \iff \forall u \text{ with } (u, v) \in D: u \text{ is assigned}$$

#### F. Dual Clause and Cube Learning
- When a conflict occurs (empty clause), Q-Resolution derives an **asserting conflict clause**.
- When a satisfying branch is reached, dual resolution derives an **asserting solution cube**.
- **Non-Chronological Backjumping:** The solver backjumps directly to the asserting level of the learned clause/cube, skipping redundant search levels.

---

### 2.2. Counterexample-Guided Abstraction Refinement (CEGAR) — CAQE

Implemented in `solvers/external.py` (CAQE adapter). Solves QBF via iterative expansion and abstraction using modern propositional SAT backends.

#### A. Universal Abstraction
Given $\Phi = \forall X \exists Y \psi(X, Y)$, CAQE formulates a relaxed propositional abstraction:
$$\text{Abs}_k = \bigwedge_{x^* \in \mathcal{U}_k} \psi(x^*, Y^{x^*})$$
where $\mathcal{U}_k = \{x^{*(1)}, \dots, x^{*(k)}\}$ is a small set of discovered universal counterexamples, and $Y^{x^*}$ represents a fresh replica of the existential variables conditioned on $x^*$.

#### B. The Dual-Engine Iteration Loop
1. **Existential Candidate Synthesis:**
   $$\text{SAT-Solve}(\text{Abs}_k) \implies Y^* \quad (\text{Candidate Model})$$
   If $\text{Abs}_k$ is **UNSAT**, the entire QBF is proven **FALSE** (the universal player wins).
2. **Universal Counterexample Search:**
   $$\text{SAT-Solve}\left(\neg \psi(X, Y^*)\right) \implies x_{\text{new}}^* \quad (\text{Counterexample})$$
   If $\neg \psi(X, Y^*)$ is **UNSAT**, no universal assignment can falsify $Y^*$. The QBF is proven **TRUE**.
3. **Refinement:**
   Add $x_{\text{new}}^*$ to $\mathcal{U}_{k+1}$, instantiate fresh existential variables $Y^{x_{\text{new}}^*}$, and add the expanded clauses $\psi(x_{\text{new}}^*, Y^{x_{\text{new}}^*})$ to $\text{Abs}_{k+1}$. Repeat.

#### C. Strengths
Dominates instances with high clause-to-variable density where a small number of universal counterexamples ($|\mathcal{U}| \ll 2^{|X|}$) suffices to refute all models.

---

### 2.3. Incremental Determinization & Skolem Synthesis — CADET

Implemented in `solvers/external.py` (CADET adapter). Specializes in $2\text{QBF}$ formulas ($\forall X \exists Y \psi(X, Y)$).

#### A. Skolem Function Synthesis
Instead of search branching, CADET synthesizes a vector of deterministic Boolean functions $F = \langle f_1(X), \dots, f_{|Y|}(X) \rangle$ such that:
$$\forall X: \psi(X, f_1(X), \dots, f_{|Y|}(X)) \equiv \text{True}$$

#### B. Incremental Determinization
1. Identifies variables $y \in Y$ whose values are uniquely determined by unit propagation under universal assumptions.
2. Formulates partial Boolean definitions $y_i \leftrightarrow \phi_i(X)$.
3. Computes prime implicants via Craig Interpolation on conflict subgraphs.
4. If a Horn or 2-CNF sub-structure is present, determinization runs in **deterministic polynomial time** $\mathcal{O}(|V|^k)$.
5. Emits certified AIGER circuits verifying formula validity.

---

### 2.4. Recursive DPLL with Shannon Expansion — Baseline Solver

Implemented in `solvers/baseline.py`. A pure Python, deterministic reference algorithm for transparent educational trace generation and formal sanity checking.

#### Algorithmic Formulation

```python
def DPLL_QBF(prefix, clauses, assignment):
    # 1. Base cases
    if len(clauses) == 0:
        return TRUE, assignment
    if any(len(c) == 0 for c in clauses):
        return FALSE, {}

    # 2. Universal Literal Reduction
    clauses = universal_reduction(prefix, clauses)

    # 3. Pure Literal Elimination
    pure_lit, qtype = find_pure_literal(prefix, clauses)
    if pure_lit:
        if qtype == EXISTENTIAL:
            return DPLL_QBF(prefix, simplify(clauses, pure_lit), {**assignment, abs(pure_lit): pure_lit > 0})
        else: # UNIVERSAL
            return DPLL_QBF(prefix, simplify(clauses, -pure_lit), {**assignment, abs(pure_lit): pure_lit < 0})

    # 4. Outermost Variable Selection
    var, qtype = prefix.outermost_variable()

    if qtype == UNIVERSAL:
        # Both subtrees must be True (Conjunction)
        sat0, t0 = DPLL_QBF(prefix.remove(var), simplify(clauses, -var), {**assignment, var: False})
        if not sat0:
            return FALSE, t0
        sat1, t1 = DPLL_QBF(prefix.remove(var), simplify(clauses, var), {**assignment, var: True})
        return sat1, merge(t0, t1)

    else: # EXISTENTIAL
        # At least one subtree must be True (Disjunction)
        sat0, t0 = DPLL_QBF(prefix.remove(var), simplify(clauses, -var), {**assignment, var: False})
        if sat0:
            return TRUE, t0
        return DPLL_QBF(prefix.remove(var), simplify(clauses, var), {**assignment, var: True})
```

---

## 3. Structural Feature Extraction Algorithms

Implemented in `qbf_engine/feature_extractor.py`. Extracts 28 structural, topological, and quantifier features in $\mathcal{O}(|C| \cdot \text{avg\_clause\_len})$ time.

### 3.1. 28-Metric Graph & Quantifier Extractor

| # | Metric Identifier | Formal Mathematical Definition | Algorithmic Purpose |
|---|---|---|---|
| 1 | `num_variables` | $n = |V|$ | Global problem dimension |
| 2 | `num_clauses` | $m = |C|$ | Constraint count |
| 3 | `num_universal` | $n_\forall = |\{v \in V \mid q(v) = \forall\}|$ | Adversarial player power |
| 4 | `num_existential` | $n_\exists = |\{v \in V \mid q(v) = \exists\}|$ | Solver player power |
| 5 | `universal_ratio` | $\rho_\forall = n_\forall / n$ | Universal variable proportion |
| 6 | `existential_ratio` | $\rho_\exists = n_\exists / n$ | Existential variable proportion |
| 7 | `clause_variable_ratio` | $\alpha = m / n$ | Constraint density / phase transition indicator |
| 8 | `num_quantifier_blocks` | $B$ | Number of alternating quantifier sets |
| 9 | `num_quantifier_alternations`| $k = B - 1$ | Alternation depth in the Polynomial Hierarchy ($\Sigma_k^P / \Pi_k^P$) |
| 10 | `avg_clause_length` | $\bar{L} = \frac{1}{m} \sum_{c \in C} |c|$ | Average constraint width |
| 11 | `min_clause_length` | $\min_{c \in C} |c|$ | Immediate unit clause vulnerability |
| 12 | `max_clause_length` | $\max_{c \in C} |c|$ | Maximum constraint span |
| 13 | `positive_literals` | $\sum_{c \in C} |\{l \in c \mid l > 0\}|$ | Positive literal frequency |
| 14 | `negative_literals` | $\sum_{c \in C} |\{l \in c \mid l < 0\}|$ | Negated literal frequency |
| 15 | `polarity_ratio` | $\text{Pos} / (\text{Pos} + \text{Neg})$ | Bias in literal polarity |
| 16 | `max_variable_occurrences` | $\max_{v \in V} \text{deg}(v)$ | Graph degree centrality maximum |
| 17 | `min_variable_occurrences` | $\min_{v \in V} \text{deg}(v)$ | Disconnected variable detection |
| 18 | `avg_variable_occurrences` | $\frac{1}{n} \sum_{v \in V} \text{deg}(v)$ | Mean variable incidence |
| 19 | `std_variable_occurrences` | $\sigma(\text{deg}(V))$ | Variance in literal distribution |
| 20 | `horn_clause_count` | $|\{c \in C \mid |\{l \in c \mid l > 0\}| \le 1\}|$ | Horn tractability indicator |
| 21 | `horn_clause_ratio` | $m_{\text{Horn}} / m$ | Proximity to polynomial Horn-SAT fragment |
| 22 | `dual_horn_clause_ratio` | $m_{\text{DualHorn}} / m$ | Dual-Horn tractability proportion |
| 23 | `binary_clause_ratio` | $|\{c \in C \mid |c| = 2\}| / m$ | 2-CNF / 2-QBF tractability component |
| 24 | `ternary_clause_ratio` | $|\{c \in C \mid |c| = 3\}| / m$ | 3-CNF component ratio |
| 25 | `first_quantifier` | $q(B_1) \in \{0 (\exists), 1 (\forall)\}$ | Outer game perspective (SAT vs Valid) |
| 26 | `outer_block_size` | $|B_1|$ | Width of initial branching step |
| 27 | `formula_depth` | Prefix depth of clause tree | Quantifier quantifier tree diameter |
| 28 | `variable_clause_entropy` | $-\sum p_i \log_2 p_i$ | Information entropy of variable occurrences |

### 3.2. Phase Transition & Complexity Indicators
In random 3-SAT, the hardness peak occurs at $\alpha \approx 4.26$. For QBF, the phase transition varies dynamically with quantifier alternation depth $k$:
$$\alpha_c(k) \approx 4.26 \cdot (1 + \beta \cdot k)$$
When $\alpha \ll \alpha_c$, formulas are under-constrained and trivially SAT/TRUE; when $\alpha \gg \alpha_c$, formulas are over-constrained and quickly refutable by universal reduction.

---

## 4. Machine Learning & Predictive Algorithms

Implemented in `ml/inference/difficulty_predictor.py` and `ml/inference/portfolio_selector.py`.

### 4.1. Supervised Difficulty Classification (Random Forest & Decision Tree)

#### A. Feature Vector Mapping
The feature vector $\mathbf{x} \in \mathbb{R}^{17}$ maps:
$$\mathbf{x} = \begin{bmatrix} n & m & \alpha & n_\forall & n_\exists & \rho_\forall & B & k & \bar{L} & L_{\min} & L_{\max} & \text{deg}_{\max} & \text{deg}_{\min} & \overline{\text{deg}} & \text{Pos} & \text{Neg} & \text{depth} \end{bmatrix}^T$$

#### B. Ensemble Voting Algorithm (Random Forest)
Given an ensemble of $T = 100$ decision trees $\{h_t(\mathbf{x})\}_{t=1}^T$:
$$\hat{P}(Y = c \mid \mathbf{x}) = \frac{1}{T} \sum_{t=1}^T \mathbb{I}(h_t(\mathbf{x}) = c), \quad c \in \{\text{EASY}, \text{MEDIUM}, \text{HARD}\}$$
$$\hat{Y} = \arg\max_{c} \hat{P}(Y = c \mid \mathbf{x})$$
Each decision tree split maximizes Information Gain via Gini Impurity reduction:
$$\Delta I_G = I_G(D) - \frac{|D_L|}{|D|} I_G(D_L) - \frac{|D_R|}{|D|} I_G(D_R), \quad I_G(S) = 1 - \sum_{i=1}^3 p_i^2$$

---

### 4.2. Hierarchical Heuristic Hardness Estimation

When offline or when confidence is below threshold $\tau < 0.60$, the system executes a rule-based inference tree:

```
IF (num_variables ≤ 8 AND num_clauses ≤ 16):
    ➔ Difficulty: EASY (Confidence: 0.95, Method: size_heuristic)
ELSE IF (num_quantifier_alternations == 0):
    IF (clause_variable_ratio < 3.5 OR clause_variable_ratio > 6.0):
        ➔ Difficulty: EASY (SAT outside phase transition)
    ELSE:
        ➔ Difficulty: MEDIUM (SAT phase transition)
ELSE IF (num_quantifier_alternations == 1 AND first_quantifier == 'a'):
    IF (num_variables ≤ 20):
        ➔ Difficulty: EASY (2QBF tractability for CADET)
    ELSE:
        ➔ Difficulty: MEDIUM
ELSE IF (num_quantifier_alternations ≥ 3 OR num_variables > 150):
    ➔ Difficulty: HARD (Deep Polynomial Hierarchy)
ELSE:
    ➔ Difficulty: MEDIUM
```

---

### 4.3. Algorithm Selection & Dynamic Portfolio Ranking

Implemented in `ml/inference/portfolio_selector.py`. Matches formula topology against solver design paradigms:

$$\text{Score}(S_i) = w_{\text{base}} + \sum_{j} w_j \cdot \mathbb{I}(\text{Condition}_j(\mathbf{x}))$$

#### Scoring Matrix Rules

| Condition / Structural Metric | CADET Score | DepQBF Score | CAQE Score | Baseline Score |
|---|:---:|:---:|:---:|:---:|
| Base Score (Installed) | +5.0 | +5.0 | +5.0 | +3.0 |
| $n \le 8$ variables (Micro-formula) | 0.0 | +1.0 | 0.0 | **+5.0 (Instant)** |
| Alternations $k = 1$ and prefix is $\forall X \exists Y$ | **+4.8 (Skolem Optimal)** | +1.5 | +1.0 | -2.0 |
| Alternations $k \ge 2$ (Multi-alternation) | -5.0 (Unsupported) | **+4.0 (QCDCL Optimal)**| +2.5 | -3.0 |
| High Clause Density ($\alpha > 6.0$) | +1.0 | +2.0 | **+4.5 (CEGAR Optimal)** | -2.0 |
| Pure Existential ($k = 0$, SAT) | 0.0 | **+4.0 (CDCL Mode)** | +2.0 | 0.0 |
| Horn Ratio $> 0.70$ | **+3.0 (Polynomial Horn)** | +1.0 | +1.0 | 0.0 |

The winning solver is selected via:
$$S^* = \arg\max_{S_i \in \text{AvailableSolvers}} \text{Score}(S_i)$$

---

## 5. Input Translation & Problem Reduction Algorithms

Implemented in `qbf_engine/input_converter.py`.

### 5.1. Natural Language Semantic Parsing & Tseitin CNF Transformation

Translates natural language logic questions (e.g., *"Is (x or y) and (not x or not y) satisfiable?"*) into canonical QDIMACS:

1. **Tokenization & Regex Lexing:** Extracts variable identifiers (`x`, `y`, `x1`), logical connectives (`and`, `or`, `implies`, `iff`, `not`), and quantifier phrases (*"for all x"*, *"there exists y"*).
2. **Abstract Syntax Tree (AST) Construction:** Parses nested logical expressions using Shunting-Yard operator precedence parsing.
3. **Tseitin Transformation Algorithm:** Converts arbitrary non-CNF logic trees into equisatisfiable 3-CNF by introducing fresh dummy variables $t_i$:
   - For subformula $A \land B \implies (t \lor \neg A \lor \neg B) \land (\neg t \lor A) \land (\neg t \lor B)$
   - For subformula $A \lor B \implies (\neg t \lor A \lor B) \land (t \lor \neg A) \land (t \lor \neg B)$
   - For subformula $A \to B \implies (\neg t \lor \neg A \lor B) \land (t \lor A) \land (t \lor \neg B)$

---

### 5.2. Numerical Subset-Sum to QBF Reduction

Translates: *"Numbers: 2, 4, 6, 8. Is there a subset whose sum is 10?"* into a quantified boolean satisfiability problem.

#### Polynomial Reduction Algorithm
Given integers $S = \{w_1, w_2, \dots, w_n\}$ and target sum $T$:
1. Introduce indicator variables $x_1, \dots, x_n \in \{0, 1\}$ where $x_i = 1 \iff w_i \in \text{Subset}$.
2. Formulate pseudo-Boolean constraint:
   $$\sum_{i=1}^n w_i \cdot x_i = T$$
3. Construct an $n \times T$ dynamic programming adder grid encoded as CNF clauses using full-adder logic:
   $$\text{Sum}_{i, j} \leftrightarrow \text{Sum}_{i-1, j} \lor (\text{Sum}_{i-1, j - w_i} \land x_i)$$
4. Prefix: $\exists x_1 \exists x_2 \dots \exists x_n$. The formula is satisfiable if and only if a subset sum equals $T$.

---

### 5.3. Canonical QDIMACS AST Lexer & Parser

Implemented in `qbf_engine/parser.py`.
- **Lexer:** Strips comments (`c ...`), validates header (`p cnf <vars> <clauses>`), and extracts quantifier lines (`a <literals> 0` for universal, `e <literals> 0` for existential).
- **Matrix Parser:** Streams zero-terminated integer clauses.
- **Complexity:** Strict linear time $\mathcal{O}(N)$ where $N$ is input character length.

---

## 6. Formal Proof & Certificate Verification Algorithms

Implemented in `qbf_engine/explainer.py` and `certificates/checkers/certificate_verifier.py`.

### 6.1. Quantifier Game Semantics Evaluation Algorithm

Under game-theoretic semantics, a QBF $\Phi$ is evaluated as a 2-player game between:
- **Universal Player ($\forall$):** Selects values for universal variables to **falsify** at least one clause.
- **Existential Player ($\exists$):** Selects values for existential variables to **satisfy** all clauses.

$$\text{Val}(\Phi) = \begin{cases} \text{TRUE} & \text{if } \exists \text{ winning strategy } \sigma_\exists \text{ such that } \forall x_\forall: \psi(x_\forall, \sigma_\exists(x_\forall)) = 1 \\ \text{FALSE} & \text{if } \exists \text{ counterexample strategy } \sigma_\forall \text{ such that } \forall x_\exists: \psi(\sigma_\forall, x_\exists) = 0 \end{cases}$$

#### Evaluation Tree Traversal Algorithm
For pedagogical walkthroughs, the explainer builds an evaluation matrix for every universal combination:
$$\forall \tau \in \{0, 1\}^{|X_\forall|}: \text{EvaluateMatrix}(\psi \mid_\tau)$$
For each clause $C_j = (l_1 \lor \dots \lor l_k)$, the literal status is checked:
$$\text{Status}(C_j \mid \tau) = \bigvee_{l \in C_j} \text{Eval}(l, \tau)$$

---

### 6.2. Independent Certificate Verification & Decision Matrix

Implemented in `certificates/checkers/certificate_verifier.py`. Validates solver truth assignments or refutation certificates with zero trust in the solver's own claims.

```
                  ┌──────────────────────┐
                  │    Solver Result     │
                  └──────────┬───────────┘
                             │
            ┌────────────────┴────────────────┐
            ▼                                 ▼
      Result = TRUE                     Result = FALSE
            │                                 │
   Verify Certificate                Verify Counterexample
   (Truth Assignment /               (Q-Resolution DAG /
    Skolem Function)                  Universal Branch)
            │                                 │
     ┌──────┴──────┐                   ┌──────┴──────┐
     ▼             ▼                   ▼             ▼
   VALID        INVALID              VALID        INVALID
     │             │                   │             │
     ▼             ▼                   ▼             ▼
  ACCEPT        REJECT              ACCEPT        REJECT
```

#### Final Decision Truth Table

| Solver Output Result | Proof Certificate Verification | Final Decision | Justification |
|:---:|:---:|:---:|---|
| **TRUE** | **VALID** | **ACCEPT** | Certified mathematical proof of validity verified by independent checker. |
| **TRUE** | **INVALID** | **REJECT** | Solver returned TRUE, but candidate model falsifies at least one clause. |
| **FALSE** | **VALID** | **ACCEPT** | Verified refutation/UNSAT proof. |
| **FALSE** | **INVALID** | **REJECT** | Refutation proof failed consistency checks. |
| **TRUE / FALSE** | **MISSING** | **UNVERIFIED** | Solver completed without outputting formal certificate; decision unconfirmed. |
| **TIMEOUT** | Any | **UNKNOWN** | Solver exceeded wall-clock resource limit. |
| **ERROR** | Any | **ERROR** | Subprocess error, parse failure, or memory crash. |

---

### 6.3. Cryptographic SHA-256 Audit Trail

To prevent result tampering and guarantee reproducibility, certificates are hashed:
$$\mathcal{H} = \text{SHA-256}(\text{QDIMACS\_TEXT} \mathbin{\Vert} \text{SOLVER\_NAME} \mathbin{\Vert} \text{RESULT} \mathbin{\Vert} \text{CERTIFICATE\_BODY})$$
The 64-character hexadecimal digest is recorded in the relational database (`Certificate.sha256_hash`) and displayed in the UI audit log.

---

## 7. AI Explanation & LLM Orchestration Algorithms

Implemented in `backend/app/services/ai_service.py` and `backend/app/api/routes/ai.py`.

### A. Provider Dynamic Dispatch Algorithm
When an AI explanation is requested, the system inspects available credentials:
1. Prioritizes user's browser-configured key in `localStorage` (`qbf_groq_key` or `qbf_openai_key`).
2. Checks backend environment variables (`GROQ_API_KEY` / `OPENAI_API_KEY`).
3. If no key is configured, falls back seamlessly to the **Built-in Authoritative Knowledge Base** (`SOLVER_KNOWLEDGE_BASE`).

### B. Context Injection & Prompt Engineering
For formula breakdowns, the system injects:
- Canonical QDIMACS formula
- Quantifier prefix partition ($X_\forall$ vs $X_\exists$)
- Computed solver result & verified certificate hash
- Quantifier game interpretation prompts

### C. LLM Endpoints & Default Models
- **Groq:** `llama-3.3-70b-versatile` (sub-second inference via LPUs).
- **OpenAI:** `gpt-4o-mini` (fast reasoning and natural language explanation).

---

## 8. Algorithmic Complexity & Benchmark Summary

| Subsystem / Engine | Primary Algorithm | Computational Complexity | Implementation |
|---|---|:---:|---|
| **DepQBF** | QCDCL + $D_{\text{std}}$ Dependency Scheme | PSPACE-complete (Worst: $\mathcal{O}(2^n)$) | C / C++ Native Executable |
| **CAQE** | Counterexample-Guided Abstraction Refinement | PSPACE-complete (Expands $\le 2^{|X_\forall|}$) | Rust Native Executable |
| **CADET** | Incremental Determinization & Craig Interpolation | Horn/2-CNF: $\mathcal{O}(n^k)$; General: $\mathcal{O}(2^n)$ | C Native Executable |
| **Baseline** | Recursive DPLL + $\forall$-Reduction | $\mathcal{O}(2^n)$ | Pure Python (`solvers/baseline.py`) |
| **Feature Extractor** | 28 Structural Graph Metrics | Linear $\mathcal{O}(m \cdot L)$ | Python (`qbf_engine/feature_extractor.py`) |
| **ML Predictor** | Random Forest / Decision Tree Inference | $\mathcal{O}(T \cdot \text{depth})$ ($< 1\,\text{ms}$) | Scikit-Learn (`ml/inference/`) |
| **Portfolio Selector**| Rule-Based Structural Scoring Matrix | $\mathcal{O}(1)$ ($< 0.1\,\text{ms}$) | Python (`ml/inference/portfolio_selector.py`) |
| **Certificate Checker**| Zero-Trust Truth Assignment Validator | Linear $\mathcal{O}(m \cdot L)$ | Python (`certificates/checkers/`) |
| **Input Converter** | Tseitin CNF Transformation & Subset-Sum Reduction | Linear $\mathcal{O}(|V| + |C|)$ | Python (`qbf_engine/input_converter.py`) |

---

*Authored for the QBF Intelligence Platform — Research & Enterprise Edition.*

