@echo off
REM Weekly digest — Sundays. Harvest new subscribers, then send via Resend.
cd /d "%~dp0"
set PY="C:\Users\hisha\AppData\Local\Programs\Python\Python312\python.exe"
%PY% subscribers.py
%PY% digest.py
