@echo off
setlocal
cd /d %~dp0\..
if not exist .venv\Scripts\activate.bat (
  py -3.11 -m venv .venv
  call .venv\Scripts\activate
  python -m pip install --upgrade pip
  pip install -r desktop_app\requirements.txt
) else (
  call .venv\Scripts\activate
)
python -m PyInstaller --noconfirm --clean --windowed --name AITradingDesk --paths . --collect-all PySide6 --collect-all pandas --collect-all yfinance desktop_app\app.py
if errorlevel 1 (
  echo Build failed. Review the PyInstaller output above.
  pause
  exit /b 1
)
echo Build output: dist\AITradingDesk
pause
