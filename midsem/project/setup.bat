@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "LOG=%~dp0setup.log"
echo ==== Setup started %date% %time% ==== > "%LOG%"
echo.
echo  Wellness companion: setting up
echo  (Details are written to setup.log)
echo.

rem ---------- optional reset: delete the environment and rebuild ----------
if /i "%~1"=="--reset" (
    echo  Reset requested: removing the old .venv folder...
    if exist ".venv" rmdir /s /q ".venv" >> "%LOG%" 2>&1
    if exist ".venv" (
        echo  [FAILED] Could not delete the .venv folder. Close any program using it, delete the folder by hand, then run setup.bat again.
        goto :end_fail
    )
)

rem ---------- 1. find Python 3.11 or newer ----------
set "PY="
for %%C in ("py -3.13" "py -3.12" "py -3.11" "py -3" "python") do (
    if not defined PY (
        %%~C -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
        if not errorlevel 1 set "PY=%%~C"
    )
)
if not defined PY (
    echo  [FAILED] Python 3.11 or newer was not found.
    echo           Fix: install Python 3.12 from https://www.python.org/downloads/ , tick "Add python.exe to PATH" during the install, then run setup.bat again.
    echo Python 3.11+ not found >> "%LOG%"
    goto :end_fail
)
echo  [ok] Python found: %PY%
echo Using %PY% >> "%LOG%"

rem ---------- 2. virtual environment ----------
if not exist ".venv\Scripts\python.exe" (
    echo  Creating the environment, this takes a moment...
    %PY% -m venv .venv >> "%LOG%" 2>&1
    if errorlevel 1 (
        echo  [FAILED] Could not create the .venv folder.
        echo           Fix: run  setup.bat --reset  to rebuild it from scratch. If it fails again, send setup.log to your developer.
        goto :end_fail
    )
)
echo  [ok] Environment ready

rem ---------- 3. install packages, trying up to three times ----------
set "TRY=1"
:install
echo  Installing packages, attempt !TRY! of 3...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt >> "%LOG%" 2>&1
if errorlevel 1 (
    if !TRY! lss 3 (
        set /a TRY+=1
        echo  The download did not work, trying again in 5 seconds...
        timeout /t 5 /nobreak >nul
        goto :install
    )
    echo  [FAILED] The packages could not be installed.
    echo           Fix: check that the internet is working, then run setup.bat again. If it keeps failing, run  setup.bat --reset
    goto :end_fail
)
echo  [ok] Packages installed

rem ---------- 4. the .env file and the Gemini key ----------
if not exist ".env" (
    copy /y ".env.example" ".env" >nul
    echo  [ok] Created the .env file
)
findstr /r /c:"^GEMINI_API_KEY=..*" ".env" >nul 2>&1
if errorlevel 1 (
    echo  [action needed] No Gemini key in the .env file yet.
    echo                  Open .env in Notepad, paste your key after GEMINI_API_KEY= , save, then run run.bat.
    echo No GEMINI_API_KEY in .env yet >> "%LOG%"
    set "NEEDKEY=1"
) else (
    echo  [ok] Gemini key found in .env
)

rem ---------- 5. quick self-check ----------
".venv\Scripts\python.exe" -m pytest -q -p no:cacheprovider >> "%LOG%" 2>&1
if errorlevel 1 (
    echo  [warning] The self-check found a problem. Details are in setup.log. The app may still work.
) else (
    echo  [ok] Self-check passed
)

echo.
echo  ============================================
echo   SETUP FINISHED
if defined NEEDKEY echo   Next: add your key to .env, then run run.bat
if not defined NEEDKEY echo   Next: run run.bat
echo  ============================================
echo ==== Setup finished OK %date% %time% ==== >> "%LOG%"
if not defined NO_PAUSE pause
exit /b 0

:end_fail
echo.
echo  ============================================
echo   SETUP DID NOT FINISH. Please read the message above.
echo  ============================================
echo ==== Setup FAILED %date% %time% ==== >> "%LOG%"
if not defined NO_PAUSE pause
exit /b 1
