@echo off
rem Fortonei ti skini (drone me ArduPilot) kai vazei tous anthropous
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python ardupilot_test.py
) else (
    python ardupilot_test.py
)
pause
