@echo off
REM Scheduled poll (every 15 min): fetch matraqa mail -> if new, build+push.
REM matraqa_mail.py exits 42 when new mail was added, 0 otherwise.
set PY="C:\Users\hisha\AppData\Local\Programs\Python\Python312\python.exe"
set LOG=%~dp0matraqa-poll.log
cd /d "%~dp0"
REM sync with GitHub first (GitHub Actions also commits daily editions).
REM -X theirs: generated docs/ conflicts keep the local copy (rebuilt right after by build.py); never leave a rebase stuck.
git pull --rebase --autostash -X theirs -q || git rebase --abort >> %LOG% 2>&1
%PY% matraqa_mail.py >> %LOG% 2>&1
if not %errorlevel%==42 exit /b 0
%PY% build.py >> %LOG% 2>&1
git add docs/ matraqa.md >> %LOG% 2>&1
git diff --cached --quiet || git commit -m "matraqa: mail notes" >> %LOG% 2>&1
git push >> %LOG% 2>&1
exit /b 0
