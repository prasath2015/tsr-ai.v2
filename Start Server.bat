@echo off
cd /d "%~dp0"
echo Starting TSR AI server...
echo.
echo When you see "Running on http://..." below, open in your browser:
echo   http://127.0.0.1:5001
echo.
python backend\app.py
echo.
echo Server stopped.
pause
