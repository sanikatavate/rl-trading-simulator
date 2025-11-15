@echo off
title RL Trading Simulator - Auto Runner

echo ===========================================
echo   ACTIVATING VIRTUAL ENVIRONMENT
echo ===========================================
call venv\Scripts\activate.bat

echo ===========================================
echo   STARTING BACKEND SERVER (Uvicorn)
echo ===========================================
start cmd /k "cd /d %cd% && uvicorn backend.app.main:app --reload --port 8000"

echo ===========================================
echo   STARTING FRONTEND SERVER (HTTP SERVER)
echo ===========================================
start cmd /k "cd /d %cd%\frontend && python run_frontend.py"

echo ===========================================
echo   OPENING BROWSER
echo ===========================================
start http://localhost:8080

echo ===========================================
echo   PROJECT STARTED SUCCESSFULLY!
echo   Backend: http://127.0.0.1:8000
echo   Frontend: http://localhost:8080
echo ===========================================
pause
