@echo off
rem Copyright 2026 Murat A. Genc. Apache-2.0.
rem Windows launcher for gencai 0.1 (gencai.cmd run / check / explain / hw).
setlocal
set "GENCAI_ROOT=%~dp0.."
if defined PYTHONPATH (
    set "PYTHONPATH=%GENCAI_ROOT%;%PYTHONPATH%"
) else (
    set "PYTHONPATH=%GENCAI_ROOT%"
)
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -m gencai %*
    exit /b %errorlevel%
)
python -m gencai %*
exit /b %errorlevel%
