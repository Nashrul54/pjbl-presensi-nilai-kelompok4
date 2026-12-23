@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo   AKADEMIKA - DASHBOARD PJBL KELOMPOK 4
echo ================================================

if not exist ".env" (
  echo [ERROR] File .env tidak ditemukan.
  echo Salin .env.example menjadi .env dan isi kredensial MySQL.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\activate.bat" (
  echo Membuat virtual environment...
  py -m venv .venv
  if errorlevel 1 goto error
)

call .venv\Scripts\activate.bat
if errorlevel 1 goto error

echo Memeriksa dependensi Python...
python -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
findstr /B /C:"ADMIN_PASSWORD_HASH=scrypt$" ".env" >nul
if errorlevel 1 (
  echo Menyiapkan login admin dashboard...
  python setup_security.py
  if errorlevel 1 goto error
)

echo.
echo Dashboard akan tersedia di: http://127.0.0.1:8000/
echo Swagger API (setelah login): http://127.0.0.1:8000/docs
echo Jangan tutup jendela ini selama dashboard digunakan.
echo Tekan CTRL+C untuk menghentikan server.
echo.
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

goto end
:error
echo.
echo [ERROR] Gagal menyiapkan atau menjalankan aplikasi.
echo Periksa Python, file .env, dan service MySQL.
pause
:end
endlocal
