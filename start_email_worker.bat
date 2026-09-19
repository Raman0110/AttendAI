@echo off
REM AttendAI async email worker (terminal 2 for demos).
REM Requires RabbitMQ on localhost:5672 and backend .venv packages.
cd /d "%~dp0"
.\.venv\Scripts\python.exe -m app.workers.email_consumer
pause
