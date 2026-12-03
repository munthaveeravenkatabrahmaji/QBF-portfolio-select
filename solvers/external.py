"""
QBF Intelligence Platform — CAQE Solver Adapter
Wraps the CAQE solver as a subprocess.
"""
from __future__ import annotations
import subprocess
import shutil
import time
import os
import tempfile
from typing import Optional
from solvers.base import BaseSolverAdapter, SolverStatus, SolverOutput, SolveResult


class CAQEAdapter(BaseSolverAdapter):
    """
    Adapter for CAQE solver (https://www.react.uni-saarland.de/tools/caqe/).
    CAQE is a CDCL-based QBF solver.
    """

    def __init__(self, executable: str = "caqe"):
        self.executable = executable

    def get_name(self) -> str:
        return "caqe"

    def get_display_name(self) -> str:
        return "CAQE"

    def _get_executable_path(self) -> Optional[str]:
        if os.path.isfile(self.executable):
            return os.path.abspath(self.executable)
        found = shutil.which(self.executable)
        if found:
            return os.path.abspath(found)
        solvers_dir = os.path.dirname(os.path.abspath(__file__))
        base = os.path.basename(self.executable)
        base_no_ext = os.path.splitext(base)[0]
        candidates = [
            os.path.join(solvers_dir, "bin", base),
            os.path.join(solvers_dir, "bin", f"{base_no_ext}.cmd"),
            os.path.join(solvers_dir, "bin", f"{base_no_ext}.bat"),
            os.path.join(solvers_dir, "bin", f"{base_no_ext}.exe"),
            os.path.join(solvers_dir, "bin", "caqe.cmd"),
            os.path.join(solvers_dir, "bin", "caqe.bat"),
            os.path.join(solvers_dir, "bin", "caqe.exe"),
            os.path.join(solvers_dir, "bin", "caqe"),
        ]
        for c in candidates:
            if os.path.isfile(c):
                return os.path.abspath(c)
        return None

    def get_version(self) -> Optional[str]:
        exe = self._get_executable_path()
        if not exe:
            return None
        try:
            use_shell = exe.endswith(('.cmd', '.bat'))
            result = subprocess.run(
                [exe, "--version"],
                capture_output=True, text=True, timeout=5,
                shell=use_shell
            )
            return (result.stdout + result.stderr).strip().split('\n')[0][:64]
        except Exception:
            return None

    def _executable_found(self) -> bool:
        return self._get_executable_path() is not None

    def is_available(self) -> bool:
        return self._executable_found()

    def get_status(self) -> SolverStatus:
        return SolverStatus.AVAILABLE if self._executable_found() else SolverStatus.NOT_INSTALLED

    def supports(self, qdimacs: str) -> bool:
        return self.is_available()

    def supports_certificates(self) -> bool:
        return True  # CAQE supports certificate generation

    def solve(self, qdimacs: str, timeout: int = 60) -> SolverOutput:
        exe = self._get_executable_path()
        if not exe:
            return SolverOutput(
                result=SolveResult.ERROR,
                error_message="CAQE is not installed. Set CAQE_PATH in .env.",
                stdout="",
                stderr="NOT_INSTALLED",
            )

        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.qdimacs', delete=False, encoding='utf-8'
        ) as tmp:
            tmp.write(qdimacs)
            tmp_path = tmp.name

        start = time.perf_counter()
        try:
            use_shell = exe.endswith(('.cmd', '.bat'))
            proc = subprocess.run(
                [exe, tmp_path],
                capture_output=True, text=True, timeout=timeout,
                shell=use_shell
            )
            elapsed_ms = (time.perf_counter() - start) * 1000
            stdout = proc.stdout.strip()
            stderr = proc.stderr.strip()
            result = self._parse_result(stdout, proc.returncode)

            # Check for DIMACS certificate output
            cert_lines = [l.strip()[2:] for l in stdout.splitlines() if l.strip().startswith('v ') or l.strip().startswith('V ')]
            cert_raw = " ".join(cert_lines) if cert_lines else None

            return SolverOutput(
                result=result,
                runtime_ms=round(elapsed_ms, 3),
                stdout=stdout,
                stderr=stderr,
                exit_code=proc.returncode,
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
                error_message=f"CAQE executable error: {e}",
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
        if exit_code == 10 or "s cnf 1" in stdout or "SATISFIABLE" in stdout.upper():
            return SolveResult.TRUE
        if exit_code == 20 or "s cnf 0" in stdout or "UNSATISFIABLE" in stdout.upper():
            return SolveResult.FALSE
        return SolveResult.UNKNOWN

    def get_description(self) -> str:
        return "CAQE is a CDCL-based QBF solver with counterexample-guided abstraction refinement."

    def get_website(self) -> str:
        return "https://www.react.uni-saarland.de/tools/caqe/"


class CADETAdapter(BaseSolverAdapter):
    """
    Adapter for CADET solver (https://github.com/MarkusRabe/cadet).
    CADET is a QBF solver focused on 2QBF instances.
    """

    def __init__(self, executable: str = "cadet"):
        self.executable = executable

    def get_name(self) -> str:
        return "cadet"

    def get_display_name(self) -> str:
        return "CADET"

    def _get_executable_path(self) -> Optional[str]:
        if os.path.isfile(self.executable):
            return self.executable
        found = shutil.which(self.executable)
        if found:
            return found
        solvers_dir = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(solvers_dir, "bin", "cadet.exe"),
            os.path.join(solvers_dir, "bin", "cadet"),
            os.path.join(solvers_dir, "bin", os.path.basename(self.executable)),
            os.path.join(solvers_dir, "bin", f"{os.path.basename(self.executable)}.exe"),
        ]
        for c in candidates:
            if os.path.isfile(c):
                return c
        return None

    def get_version(self) -> Optional[str]:
        exe = self._get_executable_path()
        if not exe:
            return None
        try:
            result = subprocess.run(
                [exe, "--version"],
                capture_output=True, text=True, timeout=5
            )
            return (result.stdout + result.stderr).strip().split('\n')[0][:64]
        except Exception:
            return None

    def _executable_found(self) -> bool:
        return self._get_executable_path() is not None

    def is_available(self) -> bool:
        return self._executable_found()

    def get_status(self) -> SolverStatus:
        return SolverStatus.AVAILABLE if self._executable_found() else SolverStatus.NOT_INSTALLED

    def supports(self, qdimacs: str) -> bool:
        """CADET primarily targets 2QBF (one alternation) instances."""
        if not self.is_available():
            return False
        try:
            from qbf_engine.parser import QDIMACSParser
            parser = QDIMACSParser()
            formula = parser.parse(qdimacs)
            # CADET supports at most 2 quantifier blocks (one alternation)
            return formula.num_quantifier_blocks <= 2
        except Exception:
            return False

    def supports_certificates(self) -> bool:
        return True

    def solve(self, qdimacs: str, timeout: int = 60) -> SolverOutput:
        exe = self._get_executable_path()
        if not exe:
            return SolverOutput(
                result=SolveResult.ERROR,
                error_message="CADET is not installed. Set CADET_PATH in .env.",
                stdout="",
                stderr="NOT_INSTALLED",
                exit_code=1,
            )

        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.qdimacs', delete=False, encoding='utf-8'
        ) as tmp:
            tmp.write(qdimacs)
            tmp_path = tmp.name

        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [exe, tmp_path],
                capture_output=True, text=True, timeout=timeout
            )
            elapsed_ms = (time.perf_counter() - start) * 1000
            stdout = proc.stdout.strip()
            stderr = proc.stderr.strip()
            result = self._parse_result(stdout, proc.returncode)

            # Check for DIMACS certificate output
            cert_lines = [l.strip()[2:] for l in stdout.splitlines() if l.strip().startswith('v ') or l.strip().startswith('V ')]
            cert_raw = " ".join(cert_lines) if cert_lines else None

            return SolverOutput(
                result=result,
                runtime_ms=round(elapsed_ms, 3),
                stdout=stdout,
                stderr=stderr,
                exit_code=proc.returncode,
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
                error_message=f"CADET executable error: {e}",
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
        if exit_code == 10 or "s cnf 1" in stdout or "SATISFIABLE" in stdout.upper():
            return SolveResult.TRUE
        if exit_code == 20 or "s cnf 0" in stdout or "UNSATISFIABLE" in stdout.upper():
            return SolveResult.FALSE
        return SolveResult.UNKNOWN

    def get_description(self) -> str:
        return "CADET is a QBF solver optimized for 2QBF instances (∃∀ or ∀∃ formulas)."

    def get_website(self) -> str:
        return "https://github.com/MarkusRabe/cadet"
