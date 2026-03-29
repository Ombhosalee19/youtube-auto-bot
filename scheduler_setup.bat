@echo off
:: ============================================================
::  scheduler_setup.bat
::  Registers the YouTube Auto Bot as a daily Windows Task
::  Run this file as Administrator ONE TIME to set it up
:: ============================================================

SET TASK_NAME=YouTuteAutoBot_DailyUpload
SET PYTHON_PATH=python
SET SCRIPT_PATH=%~dp0main.py
SET LOG_PATH=%~dp0logs\scheduler.log

echo.
echo ================================================
echo   YouTube Auto Bot - Windows Task Scheduler Setup
echo ================================================
echo.
echo This will schedule "python main.py" to run daily.
echo.

:: Ask for time
SET /P HOUR=Enter upload hour (0-23, e.g. 10 for 10 AM): 
SET /P MINUTE=Enter upload minute (0-59, e.g. 0): 

:: Format with leading zeros
IF %HOUR% LSS 10 SET HOUR=0%HOUR%
IF %MINUTE% LSS 10 SET MINUTE=0%MINUTE%

echo.
echo Scheduling task: %TASK_NAME% at %HOUR%:%MINUTE% daily...

:: Delete old task if exists
schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1

:: Create new scheduled task
:: /RU SYSTEM = run as SYSTEM (no login needed)
:: /SC DAILY /ST = daily at given start time
:: /RL HIGHEST = run with highest privileges
:: /F = force overwrite
schtasks /create ^
  /tn "%TASK_NAME%" ^
  /tr "\"%PYTHON_PATH%\" \"%SCRIPT_PATH%\" >> \"%LOG_PATH%\" 2>&1" ^
  /sc DAILY ^
  /st %HOUR%:%MINUTE% ^
  /ru SYSTEM ^
  /rl HIGHEST ^
  /f ^
  /delay 0001:00

IF %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ SUCCESS! Task scheduled for %HOUR%:%MINUTE% daily.
    echo.
    echo Settings:
    echo   Task Name : %TASK_NAME%
    echo   Script    : %SCRIPT_PATH%
    echo   Schedule  : Daily at %HOUR%:%MINUTE%
    echo   Logs      : %LOG_PATH%
    echo.
    echo ⚡ If your PC is off at %HOUR%:%MINUTE%, the task will run
    echo    automatically when you turn your PC ON later that day.
    echo.
    echo To verify, open Task Scheduler and look for: %TASK_NAME%
    echo To test now, run:  python main.py --dry-run
) ELSE (
    echo.
    echo ❌ ERROR: Task creation failed.
    echo    Try running this .bat file as Administrator.
)

echo.
pause
