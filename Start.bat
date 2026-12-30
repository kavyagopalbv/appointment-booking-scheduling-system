@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto install
py -3 -m venv .venv || python -m venv .venv || goto end
:install
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto end
echo Open http://127.0.0.1:8005 in your browser
.venv\Scripts\python.exe app.py
:end
pause
