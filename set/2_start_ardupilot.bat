@echo off
rem Kleinei tyxon palio ArduCopter.exe pou trexei akoma sto paraskinio
taskkill /F /IM ArduCopter.exe >nul 2>&1
timeout /t 1 >nul
rem Ksekinaei to ArduPilot (ArduCopter.exe tou Mission Planner) me to montelo tou AirSim
cd /d "%~dp0ardupilot"
ArduCopter.exe --model airsim-copter --sim-address 127.0.0.1 --home 40.5830,23.0330,340,0 --defaults copter.parm,airsim-quadX.parm,project-airsim-quad.param --serial0 tcp:0 -w
pause
