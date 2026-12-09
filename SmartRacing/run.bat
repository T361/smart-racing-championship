@echo off
REM Creates a virtual environment, installs requirements and launches the game.
cd /d "%~dp0"
if not exist .venv ( py -3 -m venv .venv )
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
python main.py %*
