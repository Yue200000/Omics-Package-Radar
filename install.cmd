@echo off
setlocal
set "ROOT=%~dp0"
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul
  if not errorlevel 1 (
    py -3 "%ROOT%scripts\bootstrap.py" %*
    goto :finish
  )
)
where python.exe >nul 2>nul
if not errorlevel 1 (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul
  if not errorlevel 1 (
    python "%ROOT%scripts\bootstrap.py" %*
    goto :finish
  )
)
where winget.exe >nul 2>nul
if errorlevel 1 goto :missing
choice /C YN /M "Python 3.9+ not found. Install Python 3.12 using Microsoft winget"
if errorlevel 2 goto :missing
winget install --id Python.Python.3.12 --exact --source winget
if errorlevel 1 goto :missing
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
  "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "%ROOT%scripts\bootstrap.py" %*
  goto :finish
)
if exist "%ProgramFiles%\Python312\python.exe" (
  "%ProgramFiles%\Python312\python.exe" "%ROOT%scripts\bootstrap.py" %*
  goto :finish
)
:missing
echo Python 3.9+ required. Install from https://www.python.org/downloads/ and rerun install.cmd from a new terminal.
pause
exit /b 1
:finish
set "STATUS=%ERRORLEVEL%"
if not "%STATUS%"=="0" (
  echo Omics Package Radar setup did not complete. Review the error above.
) else (
  echo Omics Package Radar finished. Review the installation status above.
)
pause
exit /b %STATUS%
