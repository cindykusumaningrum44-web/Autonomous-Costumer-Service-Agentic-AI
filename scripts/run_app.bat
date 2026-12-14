@echo off
REM Jalankan UI Streamlit AURA (entry point utama).
REM Buka http://127.0.0.1:8501 setelah muncul "You can now view your Streamlit app".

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
echo  AURA - UI Streamlit
echo  URL: http://127.0.0.1:8501
echo ============================================
echo.

python -m streamlit run streamlit_app.py --server.port 8501

pause
