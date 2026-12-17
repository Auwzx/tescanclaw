@echo off
setlocal
pushd "%~dp0" || exit /b 1
where py.exe >nul 2>&1
if errorlevel 1 (
    python.exe -X utf8 -B tescanclaw.py launch %*
) else (
    py.exe -3.11 -X utf8 -B tescanclaw.py launch %*
)
set "result=%errorlevel%"
popd
if not "%result%"=="0" if not defined TESCANCLAW_QUIET pause
exit /b %result%
