@echo off
setlocal
cd /d "%~dp0\.."
if not exist .venv\Scripts\activate.bat (
  py -3.11 -m venv .venv
  if errorlevel 1 goto :fail
)
call .venv\Scripts\activate.bat
if errorlevel 1 goto :fail
python -m pip install --upgrade pip
if errorlevel 1 goto :fail
python -m pip install -r desktop_app\requirements.txt -r desktop_app\requirements-mt5.txt
if errorlevel 1 goto :fail
python -m PyInstaller --noconfirm --clean --windowed --name AITradingDesk --paths . --hidden-import analysis.engine --hidden-import strategies.confluence --hidden-import news.provider --hidden-import news.filter --hidden-import data.provider --hidden-import config.settings --hidden-import config.instruments --hidden-import backtesting.engine --hidden-import MetaTrader5 --collect-all MetaTrader5 --collect-all tzdata desktop_app\app.py
if errorlevel 1 goto :fail
if not exist dist\AITradingDesk\AITradingDesk.exe goto :fail
echo Build output: dist\AITradingDesk
pause
exit /b 0

:fail
echo Build failed. Review the error above before retrying.
pause
exit /b 1
