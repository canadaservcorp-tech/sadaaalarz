@echo off
REM Daily 6:00 AM Montreal edition: scan press -> generate 7 articles -> publish
set PY="C:\Users\hisha\AppData\Local\Programs\Python\Python312\python.exe"
set LOG=%~dp0auto-articles.log
cd /d "%~dp0"
echo === %date% %time% === >> %LOG%
%PY% press_scan.py >> %LOG% 2>&1
%PY% auto_articles.py >> %LOG% 2>&1
%PY% build.py >> %LOG% 2>&1
git add articles/ docs/ auto/ >> %LOG% 2>&1
git diff --cached --quiet || git commit -m "auto edition %date%" >> %LOG% 2>&1
git push >> %LOG% 2>&1
exit /b 0
