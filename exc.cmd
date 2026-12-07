@echo off
rem Copyright 2026 Murat A. Genc. Apache-2.0.
rem Deprecated Windows launcher (D-048): use gencai.cmd. Same commands, plus a stderr note.
setlocal
set "EXC_ROOT=%~dp0"
if "%EXC_ROOT:~-1%"=="\" set "EXC_ROOT=%EXC_ROOT:~0,-1%"
if defined PYTHONPATH (
    set "PYTHONPATH=%EXC_ROOT%;%PYTHONPATH%"
) else (
    set "PYTHONPATH=%EXC_ROOT%"
)
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -c "import sys; from gencai.__main__ import main_exc; sys.exit(main_exc())" %*
    exit /b %errorlevel%
)
python -c "import sys; from gencai.__main__ import main_exc; sys.exit(main_exc())" %*
exit /b %errorlevel%
