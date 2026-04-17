@echo off
set "PYTHON=.\.venv\Scripts\python.exe"
set "SCRIPT=.\Solar_Lead_Scout\main.py"
set "LOG=.\Solar_Lead_Scout\logs\bot.log"
"%PYTHON%" "%SCRIPT%" >> "%LOG%" 2>&1

