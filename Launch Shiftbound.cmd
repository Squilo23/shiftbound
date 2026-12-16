@echo off
rem Shiftbound: Windows double-click launcher.
rem
rem Starts run.sh inside WSL with wsl.exe; the game window opens through WSLg.
rem Arguments are forwarded to run.sh, e.g.  "Launch Shiftbound.cmd" --max-frames 600
rem
rem The WSL distribution and project directory are worked out from this file's
rem own location (\\wsl.localhost\[distro]\[path] or \\wsl$\[distro]\[path]), so
rem nothing needs configuring when it is started from the project folder or
rem through a shortcut to it. Machine-specific overrides, e.g. for a copy kept
rem outside WSL, go in "Launch Shiftbound.local.cfg" next to this file. That
rem file is ignored by git; see README.md.

setlocal EnableExtensions DisableDelayedExpansion
title Shiftbound
set "LAUNCHER_DIR=%~dp0"
set "CONFIG_FILE=%~dpn0.local.cfg"
set "WSL_DISTRO="
set "PROJECT_DIR="
set "EXIT_CODE=1"

if "%LAUNCHER_DIR:~0,2%"=="\\" if /i "%CD%"=="%SystemRoot%" echo [The "UNC paths are not supported" notice above is expected and harmless.]

rem Detect [distro] and [path] from a \\wsl.localhost\ or \\wsl$\ location.
set "WSL_RELATIVE="
if /i "%LAUNCHER_DIR:~0,16%"=="\\wsl.localhost\" set "WSL_RELATIVE=%LAUNCHER_DIR:~16%"
if /i "%LAUNCHER_DIR:~0,7%"=="\\wsl$\" set "WSL_RELATIVE=%LAUNCHER_DIR:~7%"
if defined WSL_RELATIVE for /f "tokens=1,* delims=\" %%A in ("%WSL_RELATIVE%") do (
    set "WSL_DISTRO=%%A"
    set "PROJECT_DIR=/%%B"
)

rem Optional machine-specific overrides: KEY=VALUE lines, # starts a comment.
if exist "%CONFIG_FILE%" for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%CONFIG_FILE%") do (
    if /i "%%A"=="WSL_DISTRO" set "WSL_DISTRO=%%B"
    if /i "%%A"=="PROJECT_DIR" set "PROJECT_DIR=%%B"
)

if not defined WSL_DISTRO goto :no_location
if not defined PROJECT_DIR goto :no_location
set "PROJECT_DIR=%PROJECT_DIR:\=/%"
if "%PROJECT_DIR:~-1%"=="/" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"

where wsl.exe >nul 2>&1 || goto :no_wsl

echo Shiftbound launcher
echo   WSL distribution : %WSL_DISTRO%
echo   Project directory: %PROJECT_DIR%
if exist "%CONFIG_FILE%" echo   Settings file    : %CONFIG_FILE%
echo.

rem The distribution name is passed unquoted: wsl.exe keeps quotes as part of
rem the name ("Ubuntu" would not be found), and WSL distribution names cannot
rem contain spaces. Arguments after --exec are parsed normally, so paths are quoted.
rem wsl.exe returns -1 for its own failures, so compare with 0 instead of
rem using "if errorlevel 1" (which treats negative codes as success).
wsl.exe -d %WSL_DISTRO% --exec true
if %ERRORLEVEL% neq 0 goto :distro_failed
wsl.exe -d %WSL_DISTRO% --exec test -x "%PROJECT_DIR%/run.sh"
if %ERRORLEVEL% neq 0 goto :run_sh_missing

echo Starting the game. Its window opens through WSLg; this window closes when the game exits.
wsl.exe -d %WSL_DISTRO% --exec "%PROJECT_DIR%/run.sh" %*
set "EXIT_CODE=%ERRORLEVEL%"
if "%EXIT_CODE%"=="0" exit /b 0
echo.
echo ERROR: Shiftbound exited with code %EXIT_CODE%. See the messages above.
goto :fail

:no_location
echo ERROR: could not tell which WSL distribution and project directory to use.
echo.
echo This launcher works them out when it is started from the project folder
echo inside WSL (a \\wsl.localhost\... path) or through a shortcut to it.
echo It is currently running from:
echo     %LAUNCHER_DIR%
echo.
echo Start it from the project folder (or a shortcut to it), or create the file
echo     %CONFIG_FILE%
echo containing these two lines, with your own values ("wsl.exe --list" shows
echo the installed distributions):
echo     WSL_DISTRO=Ubuntu
echo     PROJECT_DIR=/home/your-user/path/to/shiftbound
goto :fail

:no_wsl
echo ERROR: wsl.exe was not found. Install the Windows Subsystem for Linux
echo ("wsl --install" in an administrator terminal), then set up the project
echo inside it as described in README.md.
goto :fail

:distro_failed
echo.
echo ERROR: could not start the WSL distribution "%WSL_DISTRO%".
echo Installed distributions:
wsl.exe --list --verbose
goto :fail

:run_sh_missing
echo ERROR: no executable run.sh at %PROJECT_DIR%/run.sh
echo in the WSL distribution "%WSL_DISTRO%". Check the project directory
echo (and %~n0.local.cfg, if you created one).
goto :fail

:fail
echo.
pause
exit /b %EXIT_CODE%
