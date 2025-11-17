@echo off
cls
echo ========================================
echo   Smart Classroom Assistant - SETUP
echo ========================================
echo.

REM Check Python
echo [Step 1/7] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found! Please install Python 3.8+ first.
    pause
    exit /b 1
)
python --version
echo.

REM Create virtual environment
echo [Step 2/7] Creating virtual environment...
if exist venv (
    echo Virtual environment already exists. Skipping...
) else (
    python -m venv venv
    echo Virtual environment created successfully!
)
echo.

REM Activate virtual environment
echo [Step 3/7] Activating virtual environment...
call venv\Scripts\activate.bat
echo.

REM Install dependencies
echo [Step 4/7] Installing Python packages...
pip install --upgrade pip
pip install -r requirements.txt
echo.

REM Check MongoDB
echo [Step 5/7] Checking MongoDB...
echo Please ensure MongoDB is running on localhost:27017
echo If MongoDB is not installed, download from: https://www.mongodb.com/try/download/community
echo.
timeout /t 5 /nobreak >nul

REM Setup database
echo [Step 6/7] Setting up MongoDB database...
python setup_mongodb.py
if %errorlevel% neq 0 (
    echo.
    echo WARNING: Database setup failed!
    echo Please check if MongoDB is running: mongod --version
    echo.
)
echo.

REM Train ML models (optional)
echo [Step 7/7] ML Models Setup...
echo.
echo ML model training notebooks are in the 'notebooks' folder.
echo You can train models later using Jupyter:
echo   1. Run: jupyter notebook
echo   2. Open each .ipynb file in notebooks/
echo   3. Run all cells to train and save models
echo.
echo Pre-trained models will be generated in the 'models' folder.
echo.

echo ========================================
echo   SETUP COMPLETE!
echo ========================================
echo.
echo Next Steps:
echo   1. Ensure MongoDB is running
echo   2. Run RUN_PROJECT.bat to start the application
echo   3. Login with demo credentials:
echo      Teacher: teacher@demo.com / teacher123
echo      Student: amit@demo.com / student123
echo.
echo For ML model training:
echo   - Open notebooks in Jupyter
echo   - Run cnn_training.ipynb (attendance detection)
echo   - Run text_model.ipynb (mood classification)
echo   - Run linear_regression.ipynb (score prediction)
echo   - Run final_classifier.ipynb (risk assessment)
echo.
pause
