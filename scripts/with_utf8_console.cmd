@echo off
setlocal

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0with_utf8_console.ps1" %*
exit /b %ERRORLEVEL%
