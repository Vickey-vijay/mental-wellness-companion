@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo.
    echo  Setup has not been run yet. Please run setup.bat first.
    echo.
    if not defined NO_PAUSE pause
    exit /b 1
)
if not exist ".env" (
    echo.
    echo  The .env file is missing. Please run setup.bat first.
    echo.
    if not defined NO_PAUSE pause
    exit /b 1
)
rem ---- free port: start from the documented port 8501, use the next free one if it is busy ----
set "PORT_WANTED=8501"
set "PORT=%PORT_WANTED%"
:findport
netstat -ano | findstr /R /C:":%PORT% .*LISTENING" >nul
if not errorlevel 1 (
    set /a PORT+=1
    if %PORT% LSS 8551 goto :findport
    echo.
    echo  No free port was found between %PORT_WANTED% and 8550. Run stop.bat and try again.
    echo.
    if not defined NO_PAUSE pause
    exit /b 1
)
if not "%PORT%"=="%PORT_WANTED%" (
    echo.
    echo  Port %PORT_WANTED% is busy, so the application uses port %PORT% instead.
    echo  To free port %PORT_WANTED% run stop.bat in the project that uses it.
)
where ollama >nul 2>&1
if not errorlevel 1 (
    curl -s -o nul http://127.0.0.1:11434/api/tags
    if errorlevel 1 (
        echo  Starting the model service on this laptop...
        start "" /min ollama serve
        timeout /t 4 /nobreak >nul
    )
)
echo.
echo  Starting the wellness companion at http://localhost:%PORT%
echo  Keep this window open while you use it. To stop the application close this window or double-click stop.bat.
echo.
set "STOP_WITH_WINDOW=1"
".venv\Scripts\python.exe" "%~dp0serve.py" --server.port %PORT% --server.address 127.0.0.1 --server.headless false --browser.gatherUsageStats false
if errorlevel 1 (
    echo.
    echo  The app stopped because of a problem. Details are in app.log.
    if not defined NO_PAUSE pause
    exit /b 1
)
