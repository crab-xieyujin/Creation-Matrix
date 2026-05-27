@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
echo ==========================================
echo    Toutiao Matrix Control Center Starting
echo ==========================================
echo.
echo [1/1] Launching Services (Backend + Frontend)...
npx.cmd concurrently ".venv\Scripts\python.exe -X utf8 backend/run_api.py" "cd frontend && npm.cmd run dev"
pause
endlocal
