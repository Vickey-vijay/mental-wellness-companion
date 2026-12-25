@echo off
rem Stops this application COMPLETELY: the server, its launcher process and the run.bat window.
rem Double-click it any time (also if the app keeps running after you closed a window).
rem EDIT only the MARKER line: text that appears in THIS app's start command (uvicorn, streamlit, app.py ...).
rem It only touches processes whose command line contains this folder AND the marker, so other apps are left alone.
setlocal
cd /d "%~dp0"
set "MARKER=serve.py"

echo.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$f=[IO.File]::ReadAllText('%~f0'); $i=$f.IndexOf('#'+'PS-CODE#'); & ([ScriptBlock]::Create($f.Substring($i))) -Marker '%MARKER%' -Root '%~dp0'"
echo.
pause
exit /b 0
#PS-CODE#
param([string]$Marker, [string]$Root)
$ErrorActionPreference = 'SilentlyContinue'
$root = $Root.TrimEnd('\')
$ic = [StringComparison]::OrdinalIgnoreCase

function Get-Targets {
    $all = @(Get-CimInstance Win32_Process)
    $byId = @{}
    foreach ($p in $all) { $byId[[int]$p.ProcessId] = $p }
    $found = @()
    foreach ($p in $all) {
        if ($p.ProcessId -eq $PID) { continue }
        $cmd = [string]$p.CommandLine
        if (-not $cmd -or $cmd.IndexOf($root, $ic) -lt 0) { continue }
        if ($p.Name -match '^(python|pythonw|node|streamlit)(\.exe)?$' -and $cmd.IndexOf($Marker, $ic) -ge 0) { $found += $p }
        elseif ($p.Name -ieq 'cmd.exe' -and $cmd.IndexOf('run.bat', $ic) -ge 0) { $found += $p }   # the run.bat window (started with the full path)
    }
    # the run.bat window can also have been started with a relative path (cmd /k .\run.bat): it is the parent of our server
    foreach ($p in @($found)) {
        $par = $byId[[int]$p.ParentProcessId]
        if ($par -and $par.Name -ieq 'cmd.exe' -and ([string]$par.CommandLine).IndexOf('run.bat', $ic) -ge 0 -and -not ($found | Where-Object { $_.ProcessId -eq $par.ProcessId })) { $found += $par }
    }
    $found
}

$targets = @(Get-Targets)
if ($targets.Count -eq 0) {
    Write-Output "The application is not running. Nothing to stop."
    # help with "port busy" confusion: name other programs that hold the usual ports
    foreach ($c in @(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalPort -in (8000..8010 + 8501) })) {
        $o = Get-CimInstance Win32_Process -Filter "ProcessId=$($c.OwningProcess)"
        if ($o -and $o.Name -match '^(python|pythonw|node|streamlit)(\.exe)?$') {
            Write-Output "Note: port $($c.LocalPort) is used by another program (PID $($o.ProcessId)), not started from this folder. It was left alone."
        }
    }
    exit 0
}

# remember the ports these processes listen on, so we can confirm they are free afterwards
$ports = @()
foreach ($t in $targets) { foreach ($c in @(Get-NetTCPConnection -OwningProcess $t.ProcessId -State Listen -ErrorAction SilentlyContinue)) { $ports += $c.LocalPort } }
$ports = @($ports | Sort-Object -Unique)

Write-Output "Stopping the application ($($targets.Count) processes)..."
foreach ($t in $targets) {
    if (Get-Process -Id $t.ProcessId -ErrorAction SilentlyContinue) {
        & taskkill /PID $t.ProcessId /T /F 2>&1 | Out-Null
    }
}

# check again (up to 5 seconds): anything left is stopped one more time
$left = @()
for ($i = 0; $i -lt 5; $i++) {
    Start-Sleep -Seconds 1
    $left = @(Get-Targets)
    if ($left.Count -eq 0) { break }
    foreach ($t in $left) { & taskkill /PID $t.ProcessId /T /F 2>&1 | Out-Null }
}

if ($left.Count -eq 0) {
    if ($ports.Count -gt 0) { Write-Output ("Stopped. Port " + ($ports -join ', ') + " is free.") } else { Write-Output "Stopped." }
} else {
    Write-Output "Some processes could not be stopped:"
    foreach ($t in $left) { Write-Output "  PID $($t.ProcessId) $($t.Name)" }
    Write-Output "Close them in Task Manager."
}
exit 0
