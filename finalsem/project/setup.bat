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

rem ---------- 4. the .env file ----------
if not exist ".env" (
    copy /y ".env.example" ".env" >nul
    echo  [ok] Created the .env file
)

rem ---------- 5. the local model through Ollama ----------
set "MODEL=llama3.2:3b"
for /f "tokens=1,* delims==" %%A in ('findstr /b /c:"OLLAMA_MODEL=" ".env"') do set "MODEL=%%B"
where ollama >nul 2>&1
if errorlevel 1 (
    echo  [action needed] Ollama is not installed. It runs the language model on this laptop.
    echo                  Fix: install it from https://ollama.com/download , then run setup.bat again.
    echo Ollama not found >> "%LOG%"
    set "NEEDOLLAMA=1"
) else (
    echo  [ok] Ollama found
    rem The model service must be running before "ollama list". Start it here if it is not, and never pipe the output of ollama.
    curl -s -o nul http://127.0.0.1:11434/api/tags
    if errorlevel 1 (
        echo  Starting the model service on this laptop...
        start "" /min ollama serve
        set "WAIT=0"
        :waitsvc
        timeout /t 2 /nobreak >nul
        curl -s -o nul http://127.0.0.1:11434/api/tags
        if errorlevel 1 (
            set /a WAIT+=1
            if !WAIT! lss 10 goto :waitsvc
        )
    )
    curl -s -o nul http://127.0.0.1:11434/api/tags
    if errorlevel 1 (
        echo  [action needed] The model service did not start.
        echo                  Fix: open the Ollama application from the Start menu, wait a few seconds, then run setup.bat again.
        echo Ollama service not reachable >> "%LOG%"
        set "NEEDOLLAMA=1"
        goto :selfcheck
    )
    ollama list > "%TEMP%\wellness_models.txt" 2>nul
    findstr /i /c:"!MODEL!" "%TEMP%\wellness_models.txt" >nul
    set "HAVEMODEL=!errorlevel!"
    del "%TEMP%\wellness_models.txt" >nul 2>&1
    if "!HAVEMODEL!"=="1" (
        set "PULL=1"
        :pull
        echo  Downloading the model !MODEL!, about 2 GB. This can take a while, attempt !PULL! of 3...
        ollama pull "!MODEL!" >> "%LOG%" 2>&1
        if errorlevel 1 (
            if !PULL! lss 3 (
                set /a PULL+=1
                echo  The download did not finish, trying again in 10 seconds...
                timeout /t 10 /nobreak >nul
                goto :pull
            )
            echo  [action needed] The model could not be downloaded.
            echo                  Fix: check the internet and that Ollama is running, then run setup.bat again.
            set "NEEDOLLAMA=1"
        ) else (
            echo  [ok] Model downloaded: !MODEL!
        )
    ) else (
        echo  [ok] Model already downloaded: !MODEL!
    )
)

rem ---------- 6. quick self-check ----------
:selfcheck
".venv\Scripts\python.exe" -m pytest -q -p no:cacheprovider >> "%LOG%" 2>&1
if errorlevel 1 (
    echo  [warning] The self-check found a problem. Details are in setup.log. The app may still work.
) else (
    echo  [ok] Self-check passed
)

echo.
echo  ============================================
if defined NEEDOLLAMA (
    echo   SETUP FINISHED, ONE STEP LEFT: see the action needed message above
) else (
    echo   SETUP FINISHED
    echo   Next: run run.bat
)
echo  ============================================
echo ==== Setup finished %date% %time% ==== >> "%LOG%"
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
