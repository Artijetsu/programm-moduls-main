@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
flask --app flaskr init-db
flask --app flaskr migrate-db
flask --app flaskr run --debug
pause
