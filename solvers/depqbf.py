"""
QBF Intelligence Platform — DepQBF Solver Adapter
Wraps the DepQBF solver as a subprocess.
"""
from __future__ import annotations
import subprocess
import shutil
import time
import os
from typing import Optional
from solvers.base import BaseSolverAdapter, SolverStatus, SolverOutput, SolveResult


class DepQBFAdapter(BaseSolverAdapter):
    """
    Adapter for DepQBF solver (http://lonsing.github.io/depqbf/).
    DepQBF is a search-based QBF solver that supports QDEP-based preprocessing.
    """

    def __init__(self, executable: str = "depqbf"):
        self.executable = executable
        self._version_cache: Optional[str] = None

    def get_name(self) -> str:
        return "depqbf"

    def get_display_name(self) -> str:
        return "DepQBF"

    def _get_executable_path(self) -> Optional[str]:
        if os.path.isfile(self.executable):
            return self.executable
        found = shutil.which(self.executable)
        if found:
            return found
        solvers_dir = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(solvers_dir, "bin", "depqbf.exe"),
            os.path.join(solvers_dir, "bin", "depqbf"),
            os.path.join(solvers_dir, "bin", os.path.basename(self.executable)),
            os.path.join(solvers_dir, "bin", f"{os.path.basename(self.executable)}.exe"),
        ]
        for c in candidates:
            if os.path.isfile(c):
                return c
        return None

    def get_version(self) -> Optional[str]:
        if self._version_cache is not None:
            return self._version_cache
        exe = self._get_executable_path()
        if not exe:
            return None
        try:
            result = subprocess.run(
                [exe, "--version"],
                capture_output=True, text=True, timeout=5
            )
            version_line = (result.stdout + result.stderr).strip().split('\n')[0]
            self._version_cache = version_line[:64]
            return self._version_cache
        except Exception:
            return None

    def _executable_found(self) -> bool:
        return self._get_executable_path() is not None

    def is_available(self) -> bool:
        return self._executable_found()

    def get_status(self) -> SolverStatus:
        if not self._executable_found():
            return SolverStatus.NOT_INSTALLED
        return SolverStatus.AVAILABLE

    def supports(self, qdimacs: str) -> bool:
        return self.is_available()

    def supports_certificates(self) -> bool:
        return True  # DepQBF supports --qdo and certificate output

    def solve(self, qdimacs: str, timeout: int = 60) -> SolverOutput:
        exe = self._get_executable_path()
        if not exe:
            return SolverOutput(
                result=SolveResult.ERROR,
                error_message="DepQBF is not installed. Set DEPQBF_PATH in .env.",
                stdout="",
                stderr="NOT_INSTALLED",
            )

        import tempfile
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.qdimacs', delete=False, encoding='utf-8'
        ) as tmp:
            tmp.write(qdimacs)
            tmp_path = tmp.name

        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [exe, tmp_path],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000

            stdout = proc.stdout.strip()
            stderr = proc.stderr.strip()
            exit_code = proc.returncode

            result = self._parse_result(stdout, exit_code)

            # Check if certificate/model was output
            cert_lines = [l.strip()[2:] for l in stdout.splitlines() if l.strip().startswith('v ') or l.strip().startswith('V ')]
            cert_raw = " ".join(cert_lines) if cert_lines else None

            return SolverOutput(
                result=result,
                runtime_ms=round(elapsed_ms, 3),
                stdout=stdout,
                stderr=stderr,
                exit_code=exit_code,
                certificate_raw=cert_raw,
                certificate_type="DIMACS_MODEL" if cert_raw else None,
            )
        except subprocess.TimeoutExpired:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return SolverOutput(
                result=SolveResult.TIMEOUT,
                runtime_ms=round(elapsed_ms, 3),
                timed_out=True,
                error_message=f"Solver timed out after {timeout}s",
                stdout="",
                stderr="TIMEOUT",
                exit_code=None,
            )
        except (FileNotFoundError, PermissionError) as e:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return SolverOutput(
                result=SolveResult.ERROR,
                runtime_ms=round(elapsed_ms, 3),
                error_message=f"DepQBF executable error: {e}",
                stdout="",
                stderr=str(e),
                exit_code=1,
            )
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return SolverOutput(
                result=SolveResult.ERROR,
                runtime_ms=round(elapsed_ms, 3),
                error_message=str(e),
                stdout="",
                stderr=str(e),
                exit_code=1,
            )
        finally:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

    def _parse_result(self, stdout: str, exit_code: int) -> SolveResult:
        """
        DepQBF exit codes:
          10 = TRUE (SATISFIABLE)
          20 = FALSE (UNSATISFIABLE)
          0  = UNKNOWN or other
        """
        if exit_code == 10 or "s cnf 1" in stdout or "SATISFIABLE" in stdout.upper():
            return SolveResult.TRUE
        if exit_code == 20 or "s cnf 0" in stdout or "UNSATISFIABLE" in stdout.upper():
            return SolveResult.FALSE
        return SolveResult.UNKNOWN

    def get_description(self) -> str:
        return (
            "DepQBF is a search-based QBF solver with dependency learning "
            "and QDEP-based preprocessing support."
        )

    def get_website(self) -> str:
        return "http://lonsing.github.io/depqbf/"
