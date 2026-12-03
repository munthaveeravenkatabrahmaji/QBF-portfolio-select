"""
QBF Intelligence Platform — Solver Base Adapter
All solver adapters must implement this interface.
"""
from __future__ import annotations
import abc
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from enum import Enum


class SolverStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    NOT_INSTALLED = "NOT_INSTALLED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    ERROR = "ERROR"


class SolveResult(str, Enum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNKNOWN = "UNKNOWN"
    ERROR = "ERROR"
    TIMEOUT = "TIMEOUT"


@dataclass
class SolverOutput:
    result: SolveResult
    runtime_ms: Optional[float] = None
    memory_mb: Optional[float] = None
    stdout: str = ""
    stderr: str = ""
    exit_code: Optional[int] = None
    timed_out: bool = False
    error_message: Optional[str] = None
    certificate_raw: Optional[str] = None
    certificate_type: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseSolverAdapter(abc.ABC):
    """
    Abstract base class for all QBF solver adapters.
    Never fabricate results — only return what the solver actually produces.
    """

    @abc.abstractmethod
    def get_name(self) -> str:
        """Return the internal solver name (e.g., 'depqbf', 'baseline')."""

    @abc.abstractmethod
    def get_display_name(self) -> str:
        """Return a human-readable solver name."""

    @abc.abstractmethod
    def get_version(self) -> Optional[str]:
        """Return the solver version string, or None if unavailable."""

    @abc.abstractmethod
    def is_available(self) -> bool:
        """Return True only if the solver executable is found and runnable."""

    @abc.abstractmethod
    def get_status(self) -> SolverStatus:
        """Return the solver availability status."""

    @abc.abstractmethod
    def supports(self, qdimacs: str) -> bool:
        """Return True if this solver supports the given QBF instance."""

    @abc.abstractmethod
    def solve(self, qdimacs: str, timeout: int = 60) -> SolverOutput:
        """
        Execute the solver on the given QDIMACS input.
        Must respect timeout — a timeout is NOT treated as FALSE.
        """

    @abc.abstractmethod
    def supports_certificates(self) -> bool:
        """Return True if this solver can generate certificates."""

    def get_description(self) -> str:
        return ""

    def get_website(self) -> str:
        return ""
