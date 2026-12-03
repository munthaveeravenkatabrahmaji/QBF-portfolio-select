"""
QBF Intelligence Platform — QDIMACS Parser
Parses QDIMACS format into an internal QBF representation.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass
class QuantifierBlock:
    quantifier: str  # 'a' (universal) or 'e' (existential)
    variables: List[int]


@dataclass
class QBFFormula:
    num_variables: int
    num_clauses: int
    prefix: List[QuantifierBlock]
    clauses: List[List[int]]
    raw_qdimacs: str
    comments: List[str] = field(default_factory=list)

    # ── derived properties ──────────────────────
    @property
    def universal_variables(self) -> List[int]:
        return [v for blk in self.prefix if blk.quantifier == 'a' for v in blk.variables]

    @property
    def existential_variables(self) -> List[int]:
        return [v for blk in self.prefix if blk.quantifier == 'e' for v in blk.variables]

    @property
    def num_universal(self) -> int:
        return len(self.universal_variables)

    @property
    def num_existential(self) -> int:
        return len(self.existential_variables)

    @property
    def num_quantifier_blocks(self) -> int:
        return len(self.prefix)

    @property
    def num_alternations(self) -> int:
        """Number of quantifier alternations (e.g., AEA → 2 alternations)."""
        if len(self.prefix) <= 1:
            return 0
        count = 0
        for i in range(1, len(self.prefix)):
            if self.prefix[i].quantifier != self.prefix[i - 1].quantifier:
                count += 1
        return count

    @property
    def all_declared_variables(self) -> set:
        declared = set()
        for blk in self.prefix:
            declared.update(blk.variables)
        return declared

    @property
    def effective_prefix(self) -> List[QuantifierBlock]:
        """
        Returns the effective quantifier prefix according to QDIMACS specification:
        Variables occurring in the matrix that are not explicitly quantified
        are implicitly existentially quantified in the outermost (first) quantifier block.
        """
        all_matrix_vars = set()
        for clause in self.clauses:
            for lit in clause:
                all_matrix_vars.add(abs(lit))

        declared = self.all_declared_variables
        unquantified = sorted(all_matrix_vars - declared)

        if not unquantified:
            if not self.prefix and self.num_variables > 0:
                # Pure SAT formula with declared variables: all existential
                return [QuantifierBlock(quantifier='e', variables=list(range(1, self.num_variables + 1)))]
            return list(self.prefix)

        # Prepend unquantified variables to outermost block if existential, or create new outermost block
        if self.prefix and self.prefix[0].quantifier == 'e':
            new_outer_vars = sorted(set(unquantified) | set(self.prefix[0].variables))
            return [QuantifierBlock(quantifier='e', variables=new_outer_vars)] + list(self.prefix[1:])
        else:
            return [QuantifierBlock(quantifier='e', variables=unquantified)] + list(self.prefix)


class QDIMACSParseError(Exception):
    pass


class QDIMACSParser:
    """
    Parse QDIMACS format into QBFFormula.

    QDIMACS format:
      c <comment>
      p cnf <num_vars> <num_clauses>
      a <vars> 0   <- universal quantifier block
      e <vars> 0   <- existential quantifier block
      <clause> 0   <- clause (space-separated signed integers, terminated with 0)
    """

    def parse(self, text: str) -> QBFFormula:
        lines = text.strip().splitlines()
        comments: List[str] = []
        problem_line: Optional[Tuple[int, int]] = None
        prefix: List[QuantifierBlock] = []
        clauses: List[List[int]] = []

        problem_line_seen = False
        in_clauses = False

        # State for multi-line quantifier blocks and clauses
        active_quantifier: Optional[str] = None
        active_quant_vars: List[int] = []
        current_clause: List[int] = []

        for line_no, raw_line in enumerate(lines, start=1):
            line = raw_line.strip()

            # Skip empty lines
            if not line:
                continue

            # Comment line
            if line.startswith('c ') or line == 'c':
                comments.append(line[1:].strip() if len(line) > 1 else "")
                continue

            # Problem line
            if line.startswith('p '):
                if problem_line_seen:
                    raise QDIMACSParseError(f"Line {line_no}: Duplicate problem line")
                parts = line.split()
                if len(parts) < 4:
                    raise QDIMACSParseError(f"Line {line_no}: Malformed problem line: '{line}'")
                if parts[1].lower() != 'cnf':
                    raise QDIMACSParseError(f"Line {line_no}: Expected 'cnf', got '{parts[1]}'")
                try:
                    num_vars = int(parts[2])
                    num_clauses = int(parts[3])
                except ValueError:
                    raise QDIMACSParseError(f"Line {line_no}: Non-integer counts in problem line")
                if num_vars < 0 or num_clauses < 0:
                    raise QDIMACSParseError(f"Line {line_no}: Negative variable/clause counts")
                problem_line = (num_vars, num_clauses)
                problem_line_seen = True
                continue

            if not problem_line_seen:
                raise QDIMACSParseError(f"Line {line_no}: Content before problem line")

            # Check if this line continues or starts a quantifier block
            if active_quantifier is not None or (line.startswith('a ') or line.startswith('e ') or line in ('a', 'e')):
                if in_clauses:
                    raise QDIMACSParseError(f"Line {line_no}: Quantifier block after clauses")

                tokens = line.split()
                if active_quantifier is None:
                    active_quantifier = tokens[0]
                    tokens = tokens[1:]

                try:
                    int_tokens = [int(x) for x in tokens]
                except ValueError:
                    raise QDIMACSParseError(f"Line {line_no}: Non-integer literal in quantifier block")

                for val in int_tokens:
                    if val == 0:
                        # End of quantifier block
                        if not active_quant_vars:
                            raise QDIMACSParseError(f"Line {line_no}: Empty quantifier block")
                        prefix.append(QuantifierBlock(quantifier=active_quantifier, variables=list(active_quant_vars)))
                        active_quantifier = None
                        active_quant_vars = []
                    elif val < 0:
                        raise QDIMACSParseError(f"Line {line_no}: Non-positive variable {val} in quantifier block")
                    else:
                        active_quant_vars.append(val)
                continue

            # Otherwise, this line is part of the matrix (clauses)
            in_clauses = True
            tokens = line.split()
            try:
                int_tokens = [int(x) for x in tokens]
            except ValueError:
                raise QDIMACSParseError(f"Line {line_no}: Non-integer literal in clause: '{line}'")

            for lit in int_tokens:
                if lit == 0:
                    # Clause terminated
                    clauses.append(list(current_clause))
                    current_clause = []
                else:
                    current_clause.append(lit)

        if not problem_line_seen:
            raise QDIMACSParseError("No problem line (p cnf ...) found")

        if active_quantifier is not None:
            raise QDIMACSParseError("Unterminated quantifier block: missing 0 terminator")

        if current_clause:
            raise QDIMACSParseError(f"Clause not terminated with 0: {current_clause}")

        num_vars, num_clauses_declared = problem_line

        return QBFFormula(
            num_variables=num_vars,
            num_clauses=num_clauses_declared,
            prefix=prefix,
            clauses=clauses,
            raw_qdimacs=text,
            comments=comments,
        )
