@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0MGT2_Mitarbeiter_Maximieren.py"
    if not errorlevel 1 exit /b 0
)

where python >nul 2>&1
if not errorlevel 1 (
    python "%~dp0MGT2_Mitarbeiter_Maximieren.py"
    if not errorlevel 1 exit /b 0
)

echo Das MGT2-Tool konnte nicht gestartet werden.
echo Benoetigt wird Python 3 mit Tkinter.
pause
exit /b 1
