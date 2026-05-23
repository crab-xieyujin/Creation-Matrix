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
npm run dev
pause
endlocal
