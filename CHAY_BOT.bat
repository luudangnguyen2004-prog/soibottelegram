@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist config\bot.env (
  copy config\bot.env.example config\bot.env >nul
  echo Da tao config\bot.env. Hay mo file nay, dien token va khoa, roi chay lai.
  notepad config\bot.env
  pause
  exit /b
)

if not exist .venv\Scripts\python.exe (
  echo Dang cai dat lan dau, vui long doi...
  python -m venv .venv || (echo Can cai Python 3.10+ truoc & pause & exit /b)
)
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt

if "%CAFE_DB%"=="" if exist "%APPDATA%\ERPCaPhe\cafe.db" set "CAFE_DB=%APPDATA%\ERPCaPhe\cafe.db"
if "%CAFE_DB%"=="" if exist "D:\Ai project\ERP Cà phê\data\demo.db" set "CAFE_DB=D:\Ai project\ERP Cà phê\data\demo.db"

echo Bot dang chay. Giu cua so nay mo; dong cua so la bot dung.
:loop
.venv\Scripts\python bot\bot.py
echo Bot bi dung, tu chay lai sau 10 giay...
timeout /t 10 >nul
goto loop
