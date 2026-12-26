@echo off
setlocal
cd /d "%~dp0"
py -3.14 setup-router.py install
if errorlevel 1 (
  echo See FALLBACK.md for troubleshooting.
  pause
  exit /b 1
)
py -3.14 setup-router.py status
pause
