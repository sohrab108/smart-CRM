@echo off
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Start-Smart-CRM.ps1"
if errorlevel 1 pause
