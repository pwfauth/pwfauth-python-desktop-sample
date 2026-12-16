@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 goto failed
)
rem Do not pass the app secret to the installer.
setlocal
set "PWFAUTH_SECRET="
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
endlocal
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
exit /b 0

:failed
echo Check Python 3.9 or later, Tkinter and the installation messages above.
pause
exit /b 1
