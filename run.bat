@echo off
REM Land Registry - Run Django server and Celery worker (Windows)
echo Starting Django server...
start "Django" cmd /k "cd /d %~dp0 && python manage.py runserver"
timeout /t 3 /nobreak > nul
echo Starting Celery worker (solo pool for Windows)...
start "Celery" cmd /k "cd /d %~dp0 && celery -A land_registry worker -l info --pool=solo"
echo.
echo Django: http://127.0.0.1:8000/
echo Celery worker started in separate window.
echo.
pause
