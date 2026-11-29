@echo off
rem Start the OSINT Dashboard: backend + frontend in their own windows, then the browser.
rem Double-click this file or type "start.bat" in the project folder.
setlocal
cd /d "%~dp0"
title OSINT Dashboard - starter

echo.
echo   ===============================================
echo     O S I N T   D A S H B O A R D   -  starter
echo   ===============================================
echo.

rem --- Check requirements ---
where python >nul 2>nul || (echo   [x] Python not found. Install Python 3.12 or newer. & pause & exit /b 1)
where npm >nul 2>nul || (echo   [x] Node.js/npm not found. Install Node.js 20 or newer. & pause & exit /b 1)

rem --- First run: create the Python environment ---
if not exist "backend\.venv\Scripts\python.exe" (
  echo   [+] Creating Python environment, first run only...
  python -m venv backend\.venv || goto :error
)
rem Install or update packages, fast when everything is already there
echo   [+] Checking backend packages...
backend\.venv\Scripts\python -m pip install -q --disable-pip-version-check -r backend\requirements.txt || goto :error

rem --- First run: install frontend packages ---
if not exist "frontend\node_modules" (
  echo   [+] Installing frontend packages, first run only...
  pushd frontend
  call npm install || (popd & goto :error)
  popd
)

rem --- Start the backend, unless it's already running ---
curl -s -o nul http://127.0.0.1:8000/api/health && (
  echo   [=] Backend is already running on port 8000.
) || (
  echo   [+] Starting backend in a new window...
  start "OSINT backend" /d "%~dp0backend" cmd /k ".venv\Scripts\python run.py --reload"
)

rem --- Start the frontend, unless it's already running ---
curl -s -o nul http://localhost:5173 && (
  echo   [=] Frontend is already running on port 5173.
) || (
  echo   [+] Starting frontend in a new window...
  start "OSINT frontend" /d "%~dp0frontend" cmd /k "npm run dev"
)

rem --- Wait until everything is ready, max 60 seconds ---
echo   [+] Waiting for the backend...
call :wait http://127.0.0.1:8000/api/health || (echo   [x] Backend did not start. Check the "OSINT backend" window. & pause & exit /b 1)
echo   [+] Waiting for the frontend...
call :wait http://localhost:5173 || (echo   [x] Frontend did not start. Check the "OSINT frontend" window. & pause & exit /b 1)

echo   [ok] Everything is running. Opening browser: http://localhost:5173
start "" http://localhost:5173
echo.
echo   To stop: close the "OSINT backend" and "OSINT frontend" windows.
ping -n 6 127.0.0.1 >nul
exit /b 0

rem --- Helper: try a URL every second, max 60 times ---
:wait
for /l %%i in (1,1,60) do (
  curl -s -o nul %1 && exit /b 0
  ping -n 2 127.0.0.1 >nul
)
exit /b 1

:error
echo.
echo   [x] Something went wrong during installation, see the message above.
pause
exit /b 1
