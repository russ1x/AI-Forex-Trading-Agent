@echo off
cd /d %~dp0\..
call .venv\Scripts\activate
pyinstaller --noconfirm --clean --windowed --name AITradingDesk --paths . --collect-all PySide6 desktop_app\app.py
echo Build output: dist\AITradingDesk
pause
