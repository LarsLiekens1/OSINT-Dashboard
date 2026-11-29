@echo off
rem Start het OSINT Dashboard: backend + frontend in eigen vensters, daarna de browser.
rem Dubbelklik dit bestand of typ "start.bat" in de projectmap.
setlocal
cd /d "%~dp0"
title OSINT Dashboard - starter

echo.
echo   ===============================================
echo     O S I N T   D A S H B O A R D   -  starter
echo   ===============================================
echo.

rem --- Vereisten checken ---
where python >nul 2>nul || (echo   [x] Python niet gevonden. Installeer Python 3.12 of nieuwer. & pause & exit /b 1)
where npm >nul 2>nul || (echo   [x] Node.js/npm niet gevonden. Installeer Node.js 20 of nieuwer. & pause & exit /b 1)

rem --- Eerste keer: Python-omgeving aanmaken ---
if not exist "backend\.venv\Scripts\python.exe" (
  echo   [+] Python-omgeving aanmaken, eenmalig...
  python -m venv backend\.venv || goto :fout
)
rem Pakketten installeren of bijwerken, snel als alles al aanwezig is
echo   [+] Backend-pakketten controleren...
backend\.venv\Scripts\python -m pip install -q --disable-pip-version-check -r backend\requirements.txt || goto :fout

rem --- Eerste keer: frontend-pakketten installeren ---
if not exist "frontend\node_modules" (
  echo   [+] Frontend-pakketten installeren, eenmalig...
  pushd frontend
  call npm install || (popd & goto :fout)
  popd
)

rem --- Backend starten, tenzij hij al draait ---
curl -s -o nul http://127.0.0.1:8000/api/health && (
  echo   [=] Backend draait al op poort 8000.
) || (
  echo   [+] Backend starten in een nieuw venster...
  start "OSINT backend" /d "%~dp0backend" cmd /k ".venv\Scripts\python run.py --reload"
)

rem --- Frontend starten, tenzij hij al draait ---
curl -s -o nul http://localhost:5173 && (
  echo   [=] Frontend draait al op poort 5173.
) || (
  echo   [+] Frontend starten in een nieuw venster...
  start "OSINT frontend" /d "%~dp0frontend" cmd /k "npm run dev"
)

rem --- Wachten tot alles klaar is, max 60 seconden ---
echo   [+] Wachten tot de backend klaar is...
call :wacht http://127.0.0.1:8000/api/health || (echo   [x] Backend start niet. Bekijk het venster "OSINT backend". & pause & exit /b 1)
echo   [+] Wachten tot de frontend klaar is...
call :wacht http://localhost:5173 || (echo   [x] Frontend start niet. Bekijk het venster "OSINT frontend". & pause & exit /b 1)

echo   [ok] Alles draait. Browser openen: http://localhost:5173
start "" http://localhost:5173
echo.
echo   Stoppen: sluit de vensters "OSINT backend" en "OSINT frontend".
ping -n 6 127.0.0.1 >nul
exit /b 0

rem --- Hulpfunctie: probeer een URL elke seconde, max 60 keer ---
:wacht
for /l %%i in (1,1,60) do (
  curl -s -o nul %1 && exit /b 0
  ping -n 2 127.0.0.1 >nul
)
exit /b 1

:fout
echo.
echo   [x] Er ging iets mis tijdens de installatie, zie de melding hierboven.
pause
exit /b 1
