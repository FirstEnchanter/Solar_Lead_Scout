@echo off
:: Kill any existing instance first
taskkill /F /FI "WINDOWTITLE eq Solar Lead Scout*" >nul 2>&1

:: Launch the bot silently in the background via VBScript
wscript.exe "%~dp0run_hidden.vbs"

echo Solar Lead Scout is running in the background.
echo Check Solar_Lead_Scout\logs\bot.log for activity.
timeout /t 3 >nul

