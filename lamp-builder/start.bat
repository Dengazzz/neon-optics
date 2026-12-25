@echo off
rem Lamp Builder: starts the local server and opens the page.
cd /d "%~dp0"
set PYTHONUTF8=1
py -3 server.py --auto || python server.py --auto
pause
