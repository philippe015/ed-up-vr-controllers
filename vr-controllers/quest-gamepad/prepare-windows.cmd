@echo off
setlocal
cd /d "%~dp0.."
echo Preparing optional Python libraries. No driver or game files will be installed.
set "VGAMEPAD_SKIP_VIGEMBUS_INSTALL=true"
py -3 -m venv ".venv-quest"
if errorlevel 1 goto failed
".venv-quest\Scripts\python.exe" -m pip install -r "quest-gamepad\requirements-windows.txt"
if errorlevel 1 goto failed
echo Done. Open Control Center - Quest 3 to Xbox - Test detection.
pause
exit /b 0
:failed
echo Setup interrupted. Check Python 3 and the error above.
pause
exit /b 1
