@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "output=%CD%\dist\WMplayer.exe"
echo Building WMplayer - Rust and Qt 6...
powershell.exe -NoLogo -NoProfile -File ".\scripts\build.ps1" %*
set "result=%errorlevel%"
if not "%result%"=="0" goto failed
if not exist "%output%" (
    echo [ERROR] Missing output: "%output%"
    set "result=1"
    goto failed
)
echo [OK] "%output%"
echo Keep the DLLs, plugins and assets next to WMplayer.exe.
goto done

:failed
echo [ERROR] Build failed. Check the messages above.

:done
popd
pause
exit /b %result%
