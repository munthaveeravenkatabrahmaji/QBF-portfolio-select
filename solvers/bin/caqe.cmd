@echo off
setlocal
python "%~dp0caqe_solver.py" %*
exit /b %ERRORLEVEL%
