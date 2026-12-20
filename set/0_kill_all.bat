@echo off
rem Kleinei OLA ta AirSimNH kai ArduCopter pou trexoun (kai ta kryfa)
taskkill /F /IM AirSimNH-Win64-Shipping.exe
taskkill /F /IM AirSimNH.exe
taskkill /F /IM ArduCopter.exe
rem Kleinei kai palio pilot.py pou trexei akoma (krataei ti syndesi me tin kamera)
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*pilot.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host ('Closed pilot.py, PID ' + $_.ProcessId) }"
echo.
echo Ola kleisane.
pause
