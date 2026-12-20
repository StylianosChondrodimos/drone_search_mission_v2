@echo off
rem Kleinei tyxon palio AirSimNH pou exei kollisei (kai to kryfo)
taskkill /F /IM AirSimNH-Win64-Shipping.exe >nul 2>&1
taskkill /F /IM AirSimNH.exe >nul 2>&1
timeout /t 3 >nul
rem Anoigei to AirSimNH se parathyro (oxi plires othoni)
start "" "%~dp0..\Neighborhood\AirSimNH.exe" -windowed -ResX=1280 -ResY=720
