@echo off
setlocal
set "ROOT=%~dp0"
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul
  if not errorlevel 1 (
    py -3 "%ROOT%scripts\manage.py" --global r-info
    goto :finish
  )
)
where python.exe >nul 2>nul
if not errorlevel 1 (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul
  if not errorlevel 1 (
    python "%ROOT%scripts\manage.py" --global r-info
    goto :finish
  )
)
echo Python 3.9+ required to run this diagnostic. Alternatively run R.version.string, R.home(), and .libPaths() in RStudio.
pause
exit /b 1
:finish
set "STATUS=%ERRORLEVEL%"
pause
exit /b %STATUS%
