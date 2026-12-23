@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHONUTF8=1"
set "CHECK=import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)"
set "READONLY="
set "APPROVED="
for %%A in (%*) do (
  if /I "%%~A"=="--install-missing" set "APPROVED=1"
  if /I "%%~A"=="--check-tools" set "READONLY=1"
  if /I "%%~A"=="--dry-run" set "READONLY=1"
  if /I "%%~A"=="--list-categories" set "READONLY=1"
)
call :detect
if defined PY goto :run
if defined READONLY goto :missing
where winget.exe >nul 2>nul
if errorlevel 1 goto :missing
if defined APPROVED goto :provision
choice /C YN /M "Python 3.9+ not found. Install Python 3.12 using Microsoft winget"
if errorlevel 2 goto :missing
:provision
winget install --id Python.Python.3.12 --exact --source winget
if errorlevel 1 goto :missing
call :detect
if not defined PY goto :missing
:run
"%PY%" %PREFIX% "%ROOT%scripts\bootstrap.py" %*
set "STATUS=%ERRORLEVEL%"
if defined READONLY exit /b %STATUS%
if not "%STATUS%"=="0" (
  echo Setup incomplete. See TROUBLESHOOTING.md and the report path above.
) else (
  echo Review the status above. After a shared package install, restart R and run Check-R.R.
)
pause
exit /b %STATUS%
:detect
set "PY="
set "PREFIX="
py.exe -3 -c "%CHECK%" >nul 2>nul
if not errorlevel 1 (
  set "PY=py.exe"
  set "PREFIX=-3"
  exit /b 0
)
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*" "%ProgramFiles%\Python*") do (
  if exist "%%~fD\python.exe" (
    "%%~fD\python.exe" -c "%CHECK%" >nul 2>nul
    if not errorlevel 1 (
      set "PY=%%~fD\python.exe"
      exit /b 0
    )
  )
)
python.exe -c "%CHECK%" >nul 2>nul
if not errorlevel 1 set "PY=python.exe"
exit /b 0
:missing
echo Python 3.9+ required. Install from https://www.python.org/downloads/ and rerun install.cmd from a new terminal.
if not defined READONLY pause
exit /b 1
