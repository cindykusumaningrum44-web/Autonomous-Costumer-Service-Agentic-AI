@echo off
REM Jalankan REST API AURA (FastAPI) beserta dokumentasi Swagger.
REM Swagger UI: http://127.0.0.1:8001/docs
REM Port HARUS sama dengan AURA_API_URL di .env agar frontend/api_client.py bisa konek.

cd /d "%~dp0.."

if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] venv tidak ditemukan di .venv\
    echo         Buat dulu: python -m venv .venv ^&^& pip install -r requirements.txt
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"

echo.
echo ============================================
echo  AURA - REST API
echo  Swagger : http://127.0.0.1:8001/docs
echo  Health  : http://127.0.0.1:8001/health
echo ============================================
echo.

python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload

pause
