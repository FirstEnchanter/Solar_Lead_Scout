@echo off
set "PYTHON=.\.venv\Scripts\python.exe"
set "SCRIPT=.\SolarLeadBot\main.py"
set "LOG=.\SolarLeadBot\logs\bot.log"
"%PYTHON%" "%SCRIPT%" >> "%LOG%" 2>&1
