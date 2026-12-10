@echo off
rem One-click start for Windows: validates Python (>= 3.12), creates .venv on first run,
rem installs dependencies, then opens the Streamlit UI at http://localhost:8501.
rem Works without any API key (offline NLP path). For an LLM provider: copy .env.example .env, add the key.
rem Override interpreter with: set PYTHON=C:\path\to\python.exe
setlocal
cd /d "%~dp0"

set "MIN_MAJOR=3"
set "MIN_MINOR=12"
rem The py launcher can exit 0 even when the runtime is missing, so test the printed output, not errorlevel.
set "CHECK=import sys; print('OK' if sys.version_info[:2] >= (%MIN_MAJOR%, %MIN_MINOR%) else 'OLD')"

rem ---- Locate a suitable system Python ----
if defined PYTHON goto :validate
for %%C in ("py -3.12" "py -3.13" "py -3.14" "py -3" "python3.12" "python") do (
  if not defined PYTHON (
    %%~C -c "%CHECK%" 2>nul | findstr /x "OK" >nul
    if not errorlevel 1 set "PYTHON=%%~C"
  )
)

:validate
if not defined PYTHON (
  echo ERROR: Python %MIN_MAJOR%.%MIN_MINOR%+ not found on this system. 1>&2
  echo Install it from https://www.python.org/downloads/ or set PYTHON=C:\path\to\python.exe 1>&2
  exit /b 1
)
%PYTHON% -c "%CHECK%" 2>nul | findstr /x "OK" >nul
if errorlevel 1 (
  echo ERROR: "%PYTHON%" is older than Python %MIN_MAJOR%.%MIN_MINOR%. 1>&2
  %PYTHON% --version 1>&2
  exit /b 1
)
for /f "delims=" %%V in ('%PYTHON% --version 2^>^&1') do echo Using %%V ^(%PYTHON%^)

rem ---- First-run setup ----
if not exist ".venv\Scripts\streamlit.exe" (
  echo Creating virtual environment and installing dependencies...
  if not exist ".venv\Scripts\python.exe" ( %PYTHON% -m venv .venv || goto :fail )
  ".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip || goto :fail
  ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt || goto :fail
  ".venv\Scripts\python.exe" -m pip install --quiet -e . || goto :fail
)

".venv\Scripts\python.exe" -m streamlit run src/recurtrack/ui/streamlit_app.py %*
exit /b %errorlevel%

:fail
echo Setup failed. Fix the error above and re-run ^(delete .venv if it is corrupt^). 1>&2
exit /b 1
