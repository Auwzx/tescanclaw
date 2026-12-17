@echo off
setlocal
pushd "%~dp0" || exit /b 1
where py.exe >nul 2>&1
if errorlevel 1 (
    python.exe -X utf8 -B tescanclaw.py workers %*
) else (
    py.exe -3.11 -X utf8 -B tescanclaw.py workers %*
)
set "result=%errorlevel%"
popd
if not defined TESCANCLAW_QUIET pause
exit /b %result%
