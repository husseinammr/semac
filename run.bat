@echo off
chcp 65001 >nul
echo === SEMAC: تشغيل المشروع ===
cd /d "%~dp0backend"
if not exist .venv ( python -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt )
start "SEMAC Backend" cmd /k ".venv\Scripts\python -m uvicorn app.main:app --port 8000"
cd /d "%~dp0frontend"
if not exist node_modules ( call npm install )
start "SEMAC Frontend" cmd /k "npm run dev"
timeout /t 6 >nul
start http://localhost:5173
