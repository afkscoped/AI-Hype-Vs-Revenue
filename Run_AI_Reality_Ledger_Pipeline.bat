@echo off
setlocal
set "PROJECT_ROOT=%~dp0ai-reality-ledger"
if not exist "%PROJECT_ROOT%\.venv\Scripts\python.exe" (
  echo Run Launch_AI_Reality_Ledger.bat once first so the environment is created.
  pause
  exit /b 1
)
pushd "%PROJECT_ROOT%"
".venv\Scripts\python.exe" scripts\run_research_pipeline.py
echo.
echo Pipeline finished. Press any key to close this window.
pause
popd
