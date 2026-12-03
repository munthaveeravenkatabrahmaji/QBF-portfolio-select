"""
QBF Intelligence Platform — AI Explanation Service
Provides AI-powered explanations of QBF solvers, workflows, and logic formulas
using OpenAI (ChatGPT) or Groq APIs, with rich offline fallbacks.
"""
from __future__ import annotations
import json
import os
import urllib.request
import urllib.error
from typing import Optional, Dict, Any

from app.core.config import settings

# Built-in authoritative explanations for each solver as immediate fallback
SOLVER_KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
    "depqbf": {
        "title": "DepQBF (Quantified Conflict-Driven Clause Learning)",
        "algorithm": "QCDCL with Standard & Non-Standard Dependency Schemes",
        "description": (
            "DepQBF is a state-of-the-art search-based solver for Quantified Boolean Formulas in prenex CNF. "
            "It extends modern propositional CDCL (Conflict-Driven Clause Learning) to QBF using QCDCL."
        ),
        "how_it_works": [
            "1. Prefix Scoping & Dependency Scheme: DepQBF analyzes the quantifier prefix (alternating ∀ and ∃ blocks). It computes dependency schemes (standard D_std or reflexive D_Q) to identify independent existential variables that can be decided out of quantifier order.",
            "2. Variable Selection (QBVSIDS): Heuristically branches on unassigned variables respecting quantifier dependencies, prioritizing variables that frequently appear in recent conflict clauses or cube solutions.",
            "3. Two-Watched Literals for QBF: Extends watched-literal unit propagation to track both Unit Clauses (forcing existential assignments) and Unit Cubes (forcing universal assignments).",
            "4. Q-Resolution Conflict Analysis: When an assignment violates a clause, DepQBF performs Q-resolution to derive a conflict clause, shrinks universal literals via universal reduction, and records learned asserting clauses.",
            "5. Solution Cube Learning: When all clauses are satisfied on an existential branch, DepQBF learns a dual 'cube' to block the existential player from having to re-solve similar branches.",
            "6. Non-Chronological Backjumping: Backjumps over multiple decision levels directly to the asserting level of the learned clause or cube.",
        ],
        "strengths": [
            "Exceptional on formulas with long quantifier prefixes and rich alternation depth.",
            "Effective non-standard dependency schemes that relax strict quantifier order constraints.",
            "Learns both conflict clauses (refuting existential moves) and solution cubes (guaranteeing satisfying responses).",
        ],
        "weaknesses": [
            "Can encounter exponential search tree blowups on formulas where Skolem functions are compact circuits but CNF branching is deep.",
            "High memory overhead when storing millions of learned clauses and cubes.",
        ],
        "best_for": "General QBF benchmarks, adversarial verification games, and problems with existential-first quantifier prefixes.",
    },
    "caqe": {
        "title": "CAQE (Counterexample-Guided Abstraction Refinement)",
        "algorithm": "CEGAR with Incremental SAT Backends",
        "description": (
            "CAQE is an expansion-based QBF solver built upon the Counterexample-Guided Abstraction Refinement (CEGAR) framework. "
            "It iteratively approximates the quantifier prefix using abstraction and refinement with multiple SAT solver engines."
        ),
        "how_it_works": [
            "1. Universal Abstraction: CAQE starts by projecting out universal quantifiers, solving a propositional abstraction that only considers a small subset of universal counterexamples.",
            "2. SAT Model Generation: An existential SAT solver finds candidate models for the existential variables based on currently known universal assignments.",
            "3. Counterexample Search: A dual universal SAT solver tests the candidate existential model against the full clause matrix to detect whether a universal assignment can break it.",
            "4. Refinement Loop: If a universal counterexample is found, CAQE expands the formula by creating fresh existential copies conditioned on the counterexample and adds refinement clauses.",
            "5. Termination: If no universal counterexample can falsify the candidate model, the QBF is proven TRUE. If the existential abstraction becomes UNSAT, the formula is proven FALSE.",
        ],
        "strengths": [
            "Leverages blazing-fast modern propositional SAT solvers (such as CaDiCaL and CryptoMiniSat).",
            "Extremely fast on formulas where only a few universal counterexamples are needed to establish validity or refutation.",
            "Highly competitive in the annual QBF Evaluation competitions for hard combinatorial tracks.",
        ],
        "weaknesses": [
            "Formula size grows exponentially if too many expansion copies of existential variables are required.",
            "Heavily memory intensive on formulas that cannot be effectively abstracted.",
        ],
        "best_for": "Formulas with high clause density, bounded model checking problems, and instances where the number of active counterexamples is small.",
    },
    "cadet": {
        "title": "CADET (Incremental Determinization)",
        "algorithm": "Skolem Function Synthesis for 2QBF",
        "description": (
            "CADET is a specialized QBF solver designed primarily for 2QBF formulas of the form ∀X ∃Y φ(X, Y). "
            "It determinizes existential variables by computing functional definitions (Skolem functions) incrementally."
        ),
        "how_it_works": [
            "1. Determinization Concept: For each existential variable y_j ∈ Y, CADET seeks a deterministic Boolean function f_j(X) such that φ(X, f(X)) is identically true for all X.",
            "2. Unique Prime Implicants: It builds a partial definition for each existential variable, identifying when a variable's value is uniquely determined by universal inputs.",
            "3. Incremental SAT Conflicts: When a candidate functional definition produces a conflict, CADET extracts interpolants to refine the Skolem function representation.",
            "4. Polynomial Guarantees: For formulas where the dependency structure is Horn or 2-CNF, CADET runs in polynomial time, bypassing the exponential search space.",
            "5. Proof Generation: Can directly output synthesized Skolem functions (circuits in AIGER format) that certify formula validity.",
        ],
        "strengths": [
            "World-leading performance on 2QBF instances, hardware equivalence checking, and controller synthesis.",
            "Provides full constructive proof certificates (synthesized Skolem circuits) rather than just a binary TRUE/FALSE decision.",
            "Runs in polynomial time on specific structural classes (e.g., DQBF Horn fragments).",
        ],
        "weaknesses": [
            "Restricted primarily to 2QBF (∀X ∃Y) formulas; not applicable to arbitrary multi-alternation quantifier hierarchies.",
        ],
        "best_for": "Hardware equivalence checking, circuit verification, synthesis of digital controllers, and 2QBF benchmarks.",
    },
    "baseline": {
        "title": "Baseline (Recursive DPLL & Shannon Expansion)",
        "algorithm": "Exhaustive Branch & Bound with Pure Literal Rule and Universal Reduction",
        "description": (
            "An in-memory, pure-Python reference implementation of the classical QBF resolution and DPLL search algorithm. "
            "It guarantees exact, uncorrupted solutions for educational and verification purposes."
        ),
        "how_it_works": [
            "1. Universal Literal Reduction: Removes universal literals from clauses if no existential variable in that clause depends on them.",
            "2. Pure Literal Elimination: Assigns pure existential literals to TRUE and pure universal literals to FALSE.",
            "3. Quantifier Branching: For universal variables (∀x), recurses on x=0 AND x=1 (both branches must evaluate to TRUE). For existential variables (∃y), recurses on y=0 OR y=1 (at least one branch must evaluate to TRUE).",
            "4. Base Cases: Empty clause matrix → TRUE; clause containing no literals (empty clause) → FALSE.",
            "5. Trace Generation: Records the exact evaluation tree, tracking which clauses are satisfied or falsified at each branch point.",
        ],
        "strengths": [
            "Zero external binary dependencies; runs anywhere immediately.",
            "Produces 100% transparent, auditable step-by-step traces for educational walkthroughs.",
            "Instant execution for small formulas (≤ 10 variables).",
        ],
        "weaknesses": [
            "Worst-case O(2^n) exponential time complexity, making it unsuitable for large industrial benchmarks.",
        ],
        "best_for": "Pedagogical examples, step-by-step solution visualization, unit testing, and reference verification.",
    },
}


def call_llm(
    provider: str,
    api_key: str,
    model: Optional[str],
    system_prompt: str,
    user_prompt: str,
) -> str:
    """Executes a completion request against Groq or OpenAI APIs using standard urllib."""
    if provider == "groq":
        url = "https://api.groq.com/openai/v1/chat/completions"
        chosen_model = model or "llama-3.3-70b-versatile"
    else:
        url = "https://api.openai.com/v1/chat/completions"
        chosen_model = model or "gpt-4o-mini"

    payload = {
        "model": chosen_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 1500,
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json",
            "User-Agent": "QBF-Intelligence-Platform/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp_body = resp.read().decode("utf-8")
            parsed = json.loads(resp_body)
            content = parsed["choices"][0]["message"]["content"]
            return content.strip()
    except urllib.error.HTTPError as e:
        error_msg = e.read().decode("utf-8")
        try:
            err_json = json.loads(error_msg)
            msg = err_json.get("error", {}).get("message", error_msg)
        except Exception:
            msg = error_msg
        raise RuntimeError(f"{provider.upper()} API error (HTTP {e.code}): {msg}")
    except Exception as e:
        raise RuntimeError(f"Connection to {provider.upper()} failed: {e}")


def test_api_key(provider: str, api_key: str, model: Optional[str] = None) -> Dict[str, Any]:
    """Tests if the supplied API key is valid by sending a minimal ping."""
    test_model = model or ("llama-3.3-70b-versatile" if provider == "groq" else "gpt-4o-mini")
    try:
        call_llm(
            provider=provider,
            api_key=api_key,
            model=test_model,
            system_prompt="Respond with 'OK'.",
            user_prompt="Ping",
        )
        return {
            "valid": True,
            "provider": provider,
            "model": test_model,
            "message": f"Successfully connected to {provider.upper()} API!",
        }
    except Exception as err:
        return {
            "valid": False,
            "provider": provider,
            "model": test_model,
            "error": str(err),
        }


def generate_solver_explanation(
    solver_name: str,
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    custom_question: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generates an in-depth explanation of how a solver works.
    If API key is supplied, queries ChatGPT/Groq; otherwise uses built-in knowledge base.
    """
    clean_name = solver_name.lower().strip()
    kb_data = SOLVER_KNOWLEDGE_BASE.get(clean_name, SOLVER_KNOWLEDGE_BASE["baseline"])

    # Check for API key from args or env
    used_provider = provider or "groq"
    used_key = api_key or (
        os.getenv("GROQ_API_KEY") if used_provider == "groq" else os.getenv("OPENAI_API_KEY")
    )

    ai_generated = False
    ai_text = None
    ai_error = None

    if used_key:
        system_prompt = (
            "You are an expert computational logician and SAT/QBF researcher. "
            "Explain Quantified Boolean Formula (QBF) solving algorithms with high pedagogical clarity, "
            "rigorous theoretical depth, and practical engineering insights. "
            "Use clear headings, bullet points, and code/math notations where appropriate."
        )
        if custom_question:
            user_prompt = (
                f"Topic: The '{kb_data['title']}' QBF solver.\n"
                f"Question/Task: {custom_question}\n"
                f"Please provide a thorough, structured, and detailed answer explaining how this solver operates."
            )
        else:
            user_prompt = (
                f"Provide a comprehensive, professional technical breakdown of how the '{kb_data['title']}' solver works.\n\n"
                f"Cover the following sections:\n"
                f"1. Core Algorithmic Paradigm (e.g. {kb_data['algorithm']})\n"
                f"2. Step-by-Step Execution Workflow (From QDIMACS input to decision)\n"
                f"3. Internal Data Structures & Heuristics (e.g. watched literals, dependency schemes, abstraction loops)\n"
                f"4. Theoretical Strengths vs Algorithmic Bottlenecks\n"
                f"5. Comparison with Alternative Solver Paradigms\n"
                f"6. Ideal Benchmark Classes & Use Cases"
            )

        try:
            ai_text = call_llm(
                provider=used_provider,
                api_key=used_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
            ai_generated = True
        except Exception as e:
            ai_error = str(e)

    return {
        "solver_name": clean_name,
        "title": kb_data["title"],
        "algorithm": kb_data["algorithm"],
        "description": kb_data["description"],
        "how_it_works": kb_data["how_it_works"],
        "strengths": kb_data["strengths"],
        "weaknesses": kb_data["weaknesses"],
        "best_for": kb_data["best_for"],
        "ai_explanation": ai_text,
        "ai_generated": ai_generated,
        "ai_provider": used_provider if ai_generated else None,
        "ai_error": ai_error,
    }


def generate_workflow_explanation(
    qdimacs: str,
    result: str,
    solver_name: str,
    final_decision: Optional[str] = None,
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    custom_question: Optional[str] = None,
) -> Dict[str, Any]:
    """Generates an AI-driven mathematical explanation of the solved workflow."""
    used_provider = provider or "groq"
    used_key = api_key or (
        os.getenv("GROQ_API_KEY") if used_provider == "groq" else os.getenv("OPENAI_API_KEY")
    )

    system_prompt = (
        "You are an expert QBF verifier and automated reasoning assistant. "
        "Explain QBF formulas and solver execution traces mathematically and intuitively. "
        "Highlight the quantifier game (Universal player attempting to falsify vs Existential player attempting to satisfy)."
    )

    user_prompt = (
        f"A QBF instance was solved with the following parameters:\n"
        f"- Formula (QDIMACS):\n```\n{qdimacs.strip()}\n```\n"
        f"- Solver: {solver_name}\n"
        f"- Solver Result: {result}\n"
        f"- Final Certificate Decision: {final_decision or 'ACCEPT'}\n\n"
        + (f"Specific Question: {custom_question}\n" if custom_question else
           "Explain the step-by-step reasoning behind this result: why is the formula TRUE or FALSE? "
           "Explain the quantifier game strategy, which player has a winning strategy, and why the solver succeeded.")
    )

    ai_text = None
    ai_generated = False
    ai_error = None

    if used_key:
        try:
            ai_text = call_llm(
                provider=used_provider,
                api_key=used_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
            ai_generated = True
        except Exception as e:
            ai_error = str(e)
    else:
        ai_text = (
            f"The formula evaluates to **{result}**. "
            f"Under the Quantifier Game interpretation, the {'Existential' if result == 'TRUE' else 'Universal'} "
            f"player possesses a winning strategy across all quantifier alternations. "
            f"Connect your OpenAI or Groq API key in Settings to receive tailored real-time step explanations."
        )

    return {
        "result": result,
        "solver_name": solver_name,
        "final_decision": final_decision,
        "ai_explanation": ai_text,
        "ai_generated": ai_generated,
        "ai_provider": used_provider if ai_generated else None,
        "ai_error": ai_error,
    }

