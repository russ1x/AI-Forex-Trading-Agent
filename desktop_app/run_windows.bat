@echo off
setlocal
cd /d %~dp0\..
if not exist .venv\Scripts\python.exe (
  py -3.11 -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r desktop_app\requirements.txt
python -m desktop_app.app
pause
