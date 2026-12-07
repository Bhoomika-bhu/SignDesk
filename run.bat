@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py -3
if not exist .venv\Scripts\python.exe (
  %PY% -m venv .venv || goto :fail
)
if not exist .venv\installed.ok (
  .venv\Scripts\python -m pip install -r requirements.txt || goto :fail
  echo ok> .venv\installed.ok
)
.venv\Scripts\python scripts\get_tracking.py || goto :fail
start "" cmd /c "timeout /t 4 >nul & start http://localhost:5000"
.venv\Scripts\python app.py
goto :end
:fail
echo.
echo Setup failed. Check that Python 3.10 to 3.13 is installed and you are online, then send me the text above.
:end
pause
