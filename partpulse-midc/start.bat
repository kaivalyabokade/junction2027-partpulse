@echo off
cd /d "%~dp0"
echo Starting PartPulse MIDC Full-Stack Server (Python + SQLite)...
python backend\server.py
pause
