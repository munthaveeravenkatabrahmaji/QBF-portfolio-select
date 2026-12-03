"""
QBF Intelligence Platform — Solver Registry
Manages all available solver adapters.
"""
from __future__ import annotations
from typing import Dict, List, Optional
from solvers.base import BaseSolverAdapter, SolverStatus
from solvers.baseline import BaselineSolverAdapter
from solvers.depqbf import DepQBFAdapter
from solvers.external import CAQEAdapter, CADETAdapter
from app.core.config import settings


class SolverRegistry:
    """
    Registry of all available QBF solver adapters.
    Instantiated once at startup.
    """

    def __init__(self):
        self._adapters: Dict[str, BaseSolverAdapter] = {}
        self._register_all()

    def _register_all(self):
        adapters = [
            BaselineSolverAdapter(),
            DepQBFAdapter(executable=settings.DEPQBF_PATH),
            CAQEAdapter(executable=settings.CAQE_PATH),
            CADETAdapter(executable=settings.CADET_PATH),
        ]
        for adapter in adapters:
            self._adapters[adapter.get_name()] = adapter

    def get(self, name: str) -> Optional[BaseSolverAdapter]:
        return self._adapters.get(name)

    def get_all(self) -> List[BaseSolverAdapter]:
        return list(self._adapters.values())

    def get_available(self) -> List[BaseSolverAdapter]:
        return [a for a in self._adapters.values() if a.is_available()]

    def status_summary(self) -> List[Dict]:
        result = []
        for adapter in self._adapters.values():
            result.append({
                "name": adapter.get_name(),
                "display_name": adapter.get_display_name(),
                "version": adapter.get_version(),
                "status": adapter.get_status().value,
                "supports_certificates": adapter.supports_certificates(),
                "description": adapter.get_description(),
                "website": adapter.get_website(),
            })
        return result


# Global singleton
solver_registry = SolverRegistry()
