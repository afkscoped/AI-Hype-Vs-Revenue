@echo off
setlocal EnableExtensions

rem One-click launcher for the AI Reality Ledger on Windows.
set "PROJECT_ROOT=%~dp0ai-reality-ledger"
set "PYTHON_EXE=%PROJECT_ROOT%\.venv\Scripts\python.exe"
set "PY_REQUIREMENTS=%PROJECT_ROOT%\requirements.txt"
set "PY_MARKER=%PROJECT_ROOT%\.venv\.ledger_requirements_hash"
set "CHECK_ONLY="

if /I "%~1"=="--check" set "CHECK_ONLY=1"

if not exist "%PROJECT_ROOT%" (
  echo Could not find the ai-reality-ledger folder.
  pause
  exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.11 or newer, then run this file again.
  pause
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo Node.js/npm was not found. Install Node.js 22 or newer, then run this file again.
  pause
  exit /b 1
)

if not exist "%PYTHON_EXE%" (
  echo Creating the Python virtual environment...
  python -m venv "%PROJECT_ROOT%\.venv"
  if errorlevel 1 goto :failed
)

if not exist "%PY_REQUIREMENTS%" set "PY_REQUIREMENTS=%PROJECT_ROOT%\requirements-lock.txt"
set "PY_HASH="
for /f "skip=1 tokens=1" %%H in ('certutil -hashfile "%PY_REQUIREMENTS%" SHA256') do if not defined PY_HASH set "PY_HASH=%%H"
set "INSTALLED_PY_HASH="
if exist "%PY_MARKER%" set /p INSTALLED_PY_HASH=<"%PY_MARKER%"
if /I not "%PY_HASH%"=="%INSTALLED_PY_HASH%" (
  echo Installing Python dependencies...
  "%PYTHON_EXE%" -m pip install -r "%PY_REQUIREMENTS%"
  if errorlevel 1 goto :failed
  > "%PY_MARKER%" echo %PY_HASH%
)

if not exist "%PROJECT_ROOT%\frontend\node_modules" (
  echo Installing frontend dependencies...
  pushd "%PROJECT_ROOT%\frontend"
  call npm ci
  if errorlevel 1 (
    popd
    goto :failed
  )
  popd
) else (
  echo Reusing installed frontend dependencies.
)

echo Building the frontend...
pushd "%PROJECT_ROOT%\frontend"
call npm run build
if errorlevel 1 (
  popd
  goto :failed
)
popd

echo Checking the backend snapshot...
rem Python imports the backend package relative to the project root. The
rem launcher may be started by double-click from an arbitrary working folder,
rem so make the import root explicit for this preflight too.
pushd "%PROJECT_ROOT%"
"%PYTHON_EXE%" -c "from backend.api import active_snapshot; from backend.pipeline import snapshot_path; snapshot=active_snapshot(); assert (snapshot_path(snapshot) / 'manifest.json').is_file(), snapshot; print('Backend snapshot ready:', snapshot)"
set "BACKEND_STATUS=%ERRORLEVEL%"
popd
if not "%BACKEND_STATUS%"=="0" goto :failed

if defined CHECK_ONLY (
  echo.
  echo Preflight passed: dependencies, backend snapshot, and frontend build are ready.
  exit /b 0
)

echo Starting the FastAPI backend at http://127.0.0.1:8000 ...
start "AI Reality Ledger - API" powershell.exe -NoExit -ExecutionPolicy Bypass -Command "Set-Location -LiteralPath '%PROJECT_ROOT%'; & '.\.venv\Scripts\python.exe' -m uvicorn backend.api:app --host 127.0.0.1 --port 8000"

echo Starting the Next.js frontend at http://127.0.0.1:3000 ...
start "AI Reality Ledger - UI" powershell.exe -NoExit -ExecutionPolicy Bypass -Command "Set-Location -LiteralPath '%PROJECT_ROOT%\frontend'; npm run start -- --hostname 127.0.0.1 --port 3000"

echo Waiting for the backend API to respond...
call :wait_for "http://127.0.0.1:8000/health" "backend API"
if errorlevel 1 goto :failed
echo Waiting for the dashboard to respond...
call :wait_for "http://127.0.0.1:3000" "dashboard"
if errorlevel 1 goto :failed
start "" "http://127.0.0.1:3000"
echo.
echo The application is running. Keep the two PowerShell windows open.
echo Close those windows when you are finished.
pause
exit /b 0

:failed
echo.
echo Setup failed. Read the error above, correct it, and run this file again.
pause
exit /b 1

:wait_for
set "CHECK_URL=%~1"
set "CHECK_NAME=%~2"
for /l %%I in (1,1,45) do (
  powershell.exe -NoProfile -Command "try { $response=Invoke-WebRequest -UseBasicParsing '%CHECK_URL%' -TimeoutSec 2; if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) { exit 0 } } catch {}; exit 1" >nul 2>nul
  if not errorlevel 1 (
    echo %CHECK_NAME% is ready.
    exit /b 0
  )
  timeout /t 1 /nobreak >nul
)
echo Timed out waiting for the %CHECK_NAME%. Inspect the service windows for details.
exit /b 1
