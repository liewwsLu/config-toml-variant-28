@echo off
setlocal
pushd "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m src.main %*
) else (
    python -m src.main %*
)
set "run_status=%errorlevel%"
popd
exit /b %run_status%
