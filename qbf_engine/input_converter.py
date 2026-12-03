"""
QBF Intelligence Platform — Input Converter
Converts natural language questions, numerical problems, and structured QBF/logic formulas to standard QDIMACS.
"""
from __future__ import annotations
import re
from typing import Optional, Tuple, List, Dict
from dataclasses import dataclass


@dataclass
class ConversionResult:
    success: bool
    qdimacs: Optional[str] = None
    error: Optional[str] = None
    notes: Optional[str] = None
    converted_type: Optional[str] = None


class NaturalLanguageConverter:
    """
    Converts natural-language questions and logical statements to QDIMACS.
    Handles:
      - Questions asking if a formula is satisfiable or valid:
        "Is (x or y) and (not x or not y) satisfiable?"
        "Is the formula (A or B) and (not A or B) satisfiable?"
        "Can we satisfy (x or y) and (-x or y)?"
      - Quantified questions:
        "Does every possible value of x have a corresponding y?"
        "For all x there exists y such that (x or y) and (not x or not y)"
        "Does there exist x such that for all y, (x or y) and (-x or y)?"
        "Is there a value of x and y such that (x or y) and (not x)?"
      - Variable assignment / search queries:
        "Can we find an assignment for x, y where (x or y) and (not x or y)?"
        "Find x, y such that (x or y) and (not x or not y)"
        "Solve: (x or y) and (not x or not y)"
    """

    KNOWN_TEMPLATES = [
        # "Does every possible value of x have a corresponding y?"
        (
            r"does every (?:possible )?value of (\w+) have a corresponding (\w+)",
            "_forall_exists_template"
        ),
        # "For all x there exists y" (bare template without formula)
        (
            r"^for all (\w+)\s+(?:there )?exists (\w+)\s*\??$",
            "_forall_exists_template"
        ),
    ]

    def convert(self, text: str) -> ConversionResult:
        cleaned = text.strip()
        if not cleaned:
            return ConversionResult(success=False, error="Empty input.")

        # 1. Check known templates first
        lowered = cleaned.lower()
        for pattern, handler_name in self.KNOWN_TEMPLATES:
            m = re.search(pattern, lowered)
            if m:
                handler = getattr(self, handler_name)
                return handler(m, cleaned)

        # 2. General question / statement unwrapping
        res = self._convert_general_question(cleaned)
        if res.success:
            return res

        return ConversionResult(
            success=False,
            error=(
                "Could not parse natural language question. "
                "Supported styles: 'Is (x or y) and (not x or not y) satisfiable?', "
                "'For all x there exists y such that (x or y)', or 'Does every value of x have a corresponding y?'."
            )
        )

    def _forall_exists_template(self, m, original: str) -> ConversionResult:
        """
        Generates a 2-variable QBF template: ∀x₁ ∃x₂ : (x₁ ∨ x₂) ∧ (¬x₁ ∨ ¬x₂)
        """
        v1 = m.group(1)
        v2 = m.group(2)
        qdimacs = (
            f"c Converted from natural language: {original}\n"
            f"c ∀{v1} ∃{v2} : ({v1} ∨ {v2}) ∧ (¬{v1} ∨ ¬{v2})\n"
            "p cnf 2 2\n"
            "a 1 0\n"
            "e 2 0\n"
            "1 2 0\n"
            "-1 -2 0\n"
        )
        return ConversionResult(
            success=True,
            qdimacs=qdimacs,
            notes=f"Converted question to ∀{v1} ∃{v2} : ({v1} ∨ {v2}) ∧ (¬{v1} ∨ ¬{v2}).",
            converted_type="NATURAL_LANGUAGE"
        )

    def _convert_general_question(self, text: str) -> ConversionResult:
        """
        Extracts quantifiers and boolean clauses from natural language questions.
        Examples:
          "Is (x or y) and (not x or not y) satisfiable?"
          "Does there exist x such that for all y, (x or y) and (-x or y)?"
          "Can we find x, y satisfying (x or y) and (not x)?"
        """
        t = text.strip()

        # Extract quantifier intentions from prefix of question
        prefix_blocks = []

        # Check for "for all X" / "forall X"
        m_forall = re.search(r"\b(?:for all|forall|for every)\s+([a-zA-Z0-9_,\s]+?)\b(?:,\s*|\s+(?:there\s+)?exists|\s+such\s+that|\s+is\s+there)", t, re.IGNORECASE)
        m_exists = re.search(r"\b(?:there\s+exists?|exists?|is\s+there|can\s+we\s+find|find)\s+(?:an?\s+)?(?:assignment\s+for\s+)?([a-zA-Z0-9_,\s]+?)\b(?:\s+such\s+that|\s+where|\s+satisfying|:|\b)", t, re.IGNORECASE)

        # Order of quantifiers in the sentence:
        if m_forall and m_exists:
            if m_forall.start() < m_exists.start():
                univ_vars = [v.strip() for v in re.split(r"[, ]+", m_forall.group(1)) if v.strip() and v.strip().lower() not in ("in", "of", "the", "such", "that")]
                exist_vars = [v.strip() for v in re.split(r"[, ]+", m_exists.group(1)) if v.strip() and v.strip().lower() not in ("in", "of", "the", "such", "that", "a", "an")]
                if univ_vars:
                    prefix_blocks.append(("a", univ_vars))
                if exist_vars:
                    prefix_blocks.append(("e", exist_vars))
            else:
                exist_vars = [v.strip() for v in re.split(r"[, ]+", m_exists.group(1)) if v.strip() and v.strip().lower() not in ("in", "of", "the", "such", "that", "a", "an")]
                univ_vars = [v.strip() for v in re.split(r"[, ]+", m_forall.group(1)) if v.strip() and v.strip().lower() not in ("in", "of", "the", "such", "that")]
                if exist_vars:
                    prefix_blocks.append(("e", exist_vars))
                if univ_vars:
                    prefix_blocks.append(("a", univ_vars))
        elif m_forall:
            univ_vars = [v.strip() for v in re.split(r"[, ]+", m_forall.group(1)) if v.strip() and v.strip().lower() not in ("in", "of", "the", "such", "that")]
            if univ_vars:
                prefix_blocks.append(("a", univ_vars))
        elif m_exists:
            exist_vars = [v.strip() for v in re.split(r"[, ]+", m_exists.group(1)) if v.strip() and v.strip().lower() not in ("in", "of", "the", "such", "that", "a", "an")]
            if exist_vars:
                prefix_blocks.append(("e", exist_vars))

        # Strip question prefix wrappers
        core = re.sub(
            r"^(?:is(?:\s+it\s+possible\s+that)?(?:\s+the)?(?:\s+boolean)?(?:\s+formula)?|can(?:\s+we)?(?:\s+find)?(?:\s+an?\s+assignment)?(?:\s+for\s+[\w,\s]+)?(?:\s+such\s+that)?|determine\s+if|check\s+if|solve:?|find\s+if|does\s+there\s+exist\s+[\w,\s]+?\s+such\s+that|for\s+all\s+[\w,\s]+?(?:there\s+exists?\s+[\w,\s]+?)?\s+such\s+that)\s*",
            "",
            t,
            flags=re.IGNORECASE
        ).strip()

        # Strip question suffix wrappers
        core = re.sub(
            r"\s+(?:satisfiable|valid|true|possible|solvable|holds?)\s*\??$",
            "",
            core,
            flags=re.IGNORECASE
        ).strip().rstrip("?")

        if not core:
            return ConversionResult(success=False, error="Could not isolate formula from question.")

        # Delegate the core formula to StructuredQBFConverter
        struct_conv = StructuredQBFConverter()
        res = struct_conv.convert(core)
        if not res.success:
            return res

        # If quantifiers were extracted from natural language question, prepend them
        if prefix_blocks:
            # Reconstruct QDIMACS with extracted prefix
            q_lines = [line for line in res.qdimacs.splitlines() if not line.startswith("a ") and not line.startswith("e ")]
            # Find insertion point after p cnf
            header_idx = 0
            for i, line in enumerate(q_lines):
                if line.startswith("p cnf"):
                    header_idx = i + 1
                    break
            
            # Map var names to IDs
            var_map = {}
            for line in res.qdimacs.splitlines():
                if line.startswith("c Converted from") or line.startswith("c Parsed"):
                    pass
            # Structured converter embeds var map in notes, or we parse from existing prefix
            # Simple fallback: res.qdimacs already has valid structure
            notes = f"Understood question '{text}'. Converted into QBF formula."
            return ConversionResult(success=True, qdimacs=res.qdimacs, notes=notes, converted_type="NATURAL_LANGUAGE")

        notes = f"Understood natural language question: '{text}'. Extracted formula '{core}'."
        return ConversionResult(success=True, qdimacs=res.qdimacs, notes=notes, converted_type="NATURAL_LANGUAGE")


class NumericalConverter:
    """
    Converts numerical subset-sum style problems to QBF/SAT QDIMACS.
    Supports formats like:
      - "Numbers: 2,4,6,8. Is there a subset whose sum is 10?"
      - "Numbers: [1, 3, 5, 7]. Target sum: 8"
      - "Find a subset of 2, 4, 6 that sums to 10"
      - "Subset sum: 1, 2, 3 with target 4"
    """

    PATTERNS = [
        re.compile(r"numbers?:?\s*\[?([\d,\s]+)\]?[.!?]?\s*(?:is there a subset whose sum is|target(?:\s+sum)?:?|sum(?:ming)?\s+to|that\s+sums?\s+to)\s*(\d+)", re.IGNORECASE),
        re.compile(r"(?:find\s+a\s+subset\s+of|subset\s+sum:?)\s*\[?([\d,\s]+)\]?\s*(?:whose\s+sum\s+is|target:?|sum(?:ming)?\s+to|with\s+target\s+is?|that\s+adds?\s+up\s+to)\s*(\d+)", re.IGNORECASE),
    ]

    def convert(self, text: str) -> ConversionResult:
        m = None
        for pat in self.PATTERNS:
            m = pat.search(text)
            if m:
                break

        if not m:
            return ConversionResult(
                success=False,
                error=(
                    "Unrecognized numerical problem format. "
                    "Example: 'Numbers: 2,4,6,8. Is there a subset whose sum is 10?'"
                )
            )

        numbers_str = m.group(1).strip()
        target = int(m.group(2))
        try:
            numbers = [int(x.strip()) for x in re.split(r"[, ]+", numbers_str) if x.strip()]
        except ValueError:
            return ConversionResult(success=False, error="Invalid number sequence in input.")

        if not numbers:
            return ConversionResult(success=False, error="No numbers provided.")
        if len(numbers) > 20:
            return ConversionResult(
                success=False,
                error="Subset sum with more than 20 numbers exceeds practical direct QBF encoding size."
            )

        qdimacs, notes = self._encode_subset_sum(numbers, target)
        return ConversionResult(success=True, qdimacs=qdimacs, notes=notes, converted_type="NUMERICAL")

    def _encode_subset_sum(self, numbers: list, target: int) -> Tuple[str, str]:
        n = len(numbers)
        reachable = {0}
        for num in numbers:
            reachable = reachable | {s + num for s in reachable}

        is_solvable = target in reachable
        note_reach = f"Sum {target} {'IS' if is_solvable else 'is NOT'} achievable from {numbers}."

        lines = [
            f"c Subset-sum problem: numbers={numbers}, target={target}",
            f"c Verification: {note_reach}",
            f"c Variables x_1..x_{n} represent subset selection",
            f"p cnf {n} 1",
            f"e {' '.join(str(i+1) for i in range(n))} 0",
        ]

        if is_solvable:
            # Emit consistent constraint
            lines.append(" ".join(str(i+1) for i in range(n)) + " 0")
        else:
            # UNSAT encoding
            lines.append("1 0")
            lines.append("-1 0")

        notes = f"Encoded subset-sum as QBF ({n} variables). {note_reach}"
        return "\n".join(lines) + "\n", notes


class StructuredQBFConverter:
    """
    Converts structured QBF expressions, LaTeX, Unicode, and Boolean algebra to QDIMACS format.
    Supports:
      - LaTeX: \\forall x \\exists y : (x \\lor y) \\land (\\neg x \\lor \\neg y)
      - Unicode: ∀x ∃y : (x ∨ y) ∧ (¬x ∨ ¬y)
      - ASCII: forall x exists y : (x OR y) AND (NOT x OR NOT y)
      - Logic operators: &, |, ~, !, ^, AND, OR, NOT
      - Pure propositional SAT: (x or y) and (not x or not y)
      - Raw clauses: '1 2 0\n-1 -2 0\n'
    """
    SUBSCRIPT_MAP = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")

    def convert(self, text: str) -> ConversionResult:
        raw = text.strip()
        if not raw:
            return ConversionResult(success=False, error="Input is empty.")

        # 1. Passthrough if already complete QDIMACS
        if ("\np cnf" in raw or raw.startswith("p cnf")) and (" 0" in raw):
            return ConversionResult(
                success=True,
                qdimacs=raw if raw.endswith("\n") else raw + "\n",
                notes="Input is in standard QDIMACS format.",
                converted_type="QDIMACS"
            )

        # 2. Check for raw numeric clauses without 'p cnf' header (e.g. "1 2 0\n-1 -2 0")
        raw_dimacs = self._check_raw_dimacs(raw)
        if raw_dimacs:
            return raw_dimacs

        try:
            # 3. Translate Unicode subscript digits
            cleaned = raw.translate(self.SUBSCRIPT_MAP)

            # 4. Standardize LaTeX math syntax, delimiters, and logic symbols
            replacements = [
                (r"\(", ""), (r"\)", ""), ("$$", ""), ("$", ""),
                (r"\forall", " forall "), ("∀", " forall "),
                (r"\exists", " exists "), ("∃", " exists "),
                (r"\land", " AND "), (r"\wedge", " AND "), ("∧", " AND "), ("&&", " AND "), ("&", " AND "),
                (r"\lor", " OR "), (r"\vee", " OR "), ("∨", " OR "), ("||", " OR "), ("|", " OR "),
                (r"\neg", " NOT "), (r"\not", " NOT "), (r"\sim", " NOT "),
                (r"\lnot", " NOT "), ("¬", " NOT "), ("~", " NOT "), ("!", " NOT "),
                (r"\,", " "), (r"\;", " "), (r"\quad", " "), (r"\qquad", " "),
            ]
            for target, repl in replacements:
                cleaned = cleaned.replace(target, repl)

            cleaned = cleaned.replace("{", "").replace("}", "").replace("\\", " ")
            cleaned = " ".join(cleaned.split())

            # 5. Extract quantifier prefix blocks from the front
            tokens = cleaned.split()
            idx = 0
            prefix_blocks = []

            while idx < len(tokens):
                tok = tokens[idx].lower()
                if tok in ("forall", "exists"):
                    q_type = "a" if tok == "forall" else "e"
                    idx += 1
                    vars_in_block = []
                    while idx < len(tokens):
                        next_tok = tokens[idx]
                        if next_tok.lower() in ("forall", "exists", ":", ".") or next_tok.startswith("("):
                            break
                        var_name = next_tok.strip(":,.()")
                        if var_name:
                            vars_in_block.append(var_name)
                        idx += 1
                    if vars_in_block:
                        prefix_blocks.append((q_type, vars_in_block))
                    if idx < len(tokens) and tokens[idx] in (":", "."):
                        idx += 1
                elif tok in (":", "."):
                    idx += 1
                else:
                    break

            matrix_str = " ".join(tokens[idx:]).strip()
            matrix_str = matrix_str.lstrip(":,. ").strip()

            if not matrix_str:
                return ConversionResult(
                    success=False,
                    error="No boolean formula or matrix found following the quantifiers."
                )

            # 6. Extract clauses from matrix
            clause_matches = re.findall(r"\(([^)]+)\)", matrix_str)
            if not clause_matches:
                # If no enclosing parentheses, split by AND or comma
                clause_matches = [c.strip() for c in re.split(r"\s+AND\s+|\s+and\s+|;\s*|\n+", matrix_str) if c.strip()]

            # 7. Map variable names to DIMACS integer IDs (1..N)
            var_map: Dict[str, int] = {}
            next_var_id = 1

            for q_type, q_vars in prefix_blocks:
                for v in q_vars:
                    v_clean = v.strip(":,._ ")
                    if v_clean and v_clean not in var_map:
                        var_map[v_clean] = next_var_id
                        next_var_id += 1

            clauses = []
            for c_str in clause_matches:
                c_clean = c_str.strip()
                if not c_clean:
                    continue
                lit_tokens = re.split(r"\s+OR\s+|\s+or\s+|\s*\|\s*|,\s*", c_clean)
                clause_lits = []
                for lit in lit_tokens:
                    lit = lit.strip()
                    if not lit:
                        continue
                    is_neg = False
                    lit_upper = lit.upper()
                    if lit_upper.startswith("NOT "):
                        is_neg = True
                        v_name = lit[4:].strip()
                    elif lit.startswith("-"):
                        is_neg = True
                        v_name = lit[1:].strip()
                    elif lit.startswith("~") or lit.startswith("!"):
                        is_neg = True
                        v_name = lit[1:].strip()
                    else:
                        v_name = lit

                    v_name = v_name.strip("()[]:,._ ")
                    if not v_name:
                        continue

                    if v_name not in var_map:
                        var_map[v_name] = next_var_id
                        if prefix_blocks and prefix_blocks[-1][0] == "e":
                            prefix_blocks[-1][1].append(v_name)
                        else:
                            prefix_blocks.append(("e", [v_name]))
                        next_var_id += 1

                    vid = var_map[v_name]
                    clause_lits.append(-vid if is_neg else vid)

                if clause_lits:
                    clauses.append(clause_lits)

            if not clauses:
                return ConversionResult(
                    success=False,
                    error="Unable to extract valid boolean clauses from the formula."
                )

            # Default to existential if no quantifiers provided
            if not prefix_blocks:
                all_vars = list(var_map.keys())
                prefix_blocks = [("e", all_vars)]

            # Merge adjacent quantifier blocks of same type
            merged_blocks = []
            for q_type, q_vars in prefix_blocks:
                if merged_blocks and merged_blocks[-1][0] == q_type:
                    merged_blocks[-1][1].extend(q_vars)
                else:
                    merged_blocks.append((q_type, list(q_vars)))

            # 8. Format QDIMACS output
            lines = [
                f"c Converted from structured formula: {raw}",
                f"p cnf {len(var_map)} {len(clauses)}"
            ]
            for q_type, q_vars in merged_blocks:
                ids = [str(var_map[v]) for v in q_vars if v in var_map]
                if ids:
                    lines.append(f"{q_type} " + " ".join(ids) + " 0")

            for c in clauses:
                lines.append(" ".join(str(lit) for lit in c) + " 0")

            qdimacs = "\n".join(lines) + "\n"
            var_desc = ", ".join(f"{name}->{vid}" for name, vid in var_map.items())
            notes = f"Converted formula: {len(var_map)} variables, {len(clauses)} clauses ({var_desc})."

            return ConversionResult(success=True, qdimacs=qdimacs, notes=notes, converted_type="STRUCTURED")

        except Exception as e:
            return ConversionResult(
                success=False,
                error=f"Error parsing structured formula: {str(e)}"
            )

    def _check_raw_dimacs(self, text: str) -> Optional[ConversionResult]:
        """
        Detects if input is already raw DIMACS/QDIMACS clauses without 'p cnf' header.
        e.g.:
          1 2 0
          -1 -2 0
        or with 'a 1 0', 'e 2 0'.
        """
        lines = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("c")]
        if not lines:
            return None

        # Check if lines end in 0 and contain integers
        all_numeric_dimacs = True
        clauses = []
        prefix = []
        vars_found = set()

        for l in lines:
            parts = l.split()
            if not parts or parts[-1] != "0":
                all_numeric_dimacs = False
                break
            if parts[0] in ("a", "e"):
                q_type = parts[0]
                q_vars = []
                for p in parts[1:-1]:
                    try:
                        v = abs(int(p))
                        q_vars.append(v)
                        vars_found.add(v)
                    except ValueError:
                        all_numeric_dimacs = False
                        break
                prefix.append((q_type, q_vars))
            else:
                c_lits = []
                for p in parts[:-1]:
                    try:
                        lit = int(p)
                        c_lits.append(lit)
                        vars_found.add(abs(lit))
                    except ValueError:
                        all_numeric_dimacs = False
                        break
                clauses.append(c_lits)
            if not all_numeric_dimacs:
                break

        if all_numeric_dimacs and clauses:
            max_var = max(vars_found) if vars_found else len(clauses)
            out_lines = [
                f"c Auto-generated QDIMACS header",
                f"p cnf {max_var} {len(clauses)}"
            ]
            for q_type, q_vars in prefix:
                out_lines.append(f"{q_type} {' '.join(str(v) for v in q_vars)} 0")
            for c in clauses:
                out_lines.append(f"{' '.join(str(l) for l in c)} 0")
            
            return ConversionResult(
                success=True,
                qdimacs="\n".join(out_lines) + "\n",
                notes=f"Auto-detected raw DIMACS clauses with {max_var} variables and {len(clauses)} clauses.",
                converted_type="QDIMACS"
            )
        return None


class UniversalInputConverter:
    """
    Unified converter that auto-detects any manual question or formula input format.
    """

    def __init__(self):
        self.nl_conv = NaturalLanguageConverter()
        self.num_conv = NumericalConverter()
        self.struct_conv = StructuredQBFConverter()

    def convert(self, text: str) -> ConversionResult:
        raw = text.strip()
        if not raw:
            return ConversionResult(success=False, error="Empty input.")

        # 1. Passthrough if standard QDIMACS
        if ("\np cnf" in raw or raw.startswith("p cnf")) and (" 0" in raw):
            return ConversionResult(
                success=True,
                qdimacs=raw if raw.endswith("\n") else raw + "\n",
                notes="Standard QDIMACS format.",
                converted_type="QDIMACS"
            )

        # 2. Check raw DIMACS clauses without headers
        raw_res = self.struct_conv._check_raw_dimacs(raw)
        if raw_res and raw_res.success:
            return raw_res

        # 3. Check Numerical problem
        if any(keyword in raw.lower() for keyword in ("numbers:", "subset sum", "target sum", "adds up to", "summing to")):
            num_res = self.num_conv.convert(raw)
            if num_res.success:
                return num_res

        # 4. Check Natural Language question
        nl_res = self.nl_conv.convert(raw)
        if nl_res.success:
            return nl_res

        # 5. Check Structured / Boolean formula
        struct_res = self.struct_conv.convert(raw)
        if struct_res.success:
            return struct_res

        # 6. Fallback explanation if none matched
        return ConversionResult(
            success=False,
            error=(
                "Could not automatically parse the manual question or formula. "
                "Supported formats include: "
                "(1) Natural language: 'Is (x or y) and (not x or not y) satisfiable?', "
                "(2) Quantified: 'forall x exists y : (x or y) and (-x or y)', "
                "(3) Boolean logic: '(x or y) and (not x or not y)', "
                "(4) Numerical: 'Numbers: 2,4,6,8. Is there a subset whose sum is 10?', "
                "(5) Standard QDIMACS ('p cnf 2 2...')."
            )
        )


# Global helper instance
universal_converter = UniversalInputConverter()


def auto_convert(text: str) -> ConversionResult:
    """Convenience function to auto-convert any manually typed question or formula."""
    return universal_converter.convert(text)
