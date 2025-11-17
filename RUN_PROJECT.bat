@echo off
echo ========================================
echo   Smart Classroom Assistant - LAUNCH
echo ========================================
echo.

echo [1/3] Activating virtual environment...
call venv\Scripts\activate.bat
echo.

echo [2/3] Starting Flask Backend Server...
start "Backend Server" cmd /k "cd /d "%~dp0" && venv\Scripts\activate.bat && python backend\app.py"
echo Backend server starting at http://localhost:5000
echo.

timeout /t 3 /nobreak >nul

echo [3/3] Opening Frontend in Browser...
start http://localhost:5000/
echo.

echo ========================================
echo   Application is LIVE!
echo   Frontend: http://localhost:5000/
echo   Backend API: http://localhost:5000/api
echo ========================================
echo.
echo Login Credentials:
echo   Teacher: teacher@demo.com / teacher123
echo   Student: amit@demo.com / student123
echo.
echo Press any key to exit...
pause >nul
