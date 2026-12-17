@echo off
REM Publish المطرقة instantly: fetch mail -> build -> push (~5 min live)
set PY="C:\Users\hisha\AppData\Local\Programs\Python\Python312\python.exe"
cd /d "%~dp0"
REM sync with GitHub first (GitHub Actions also commits daily editions)
git pull --rebase --autostash -q
%PY% matraqa_mail.py
%PY% build.py
git add docs/ matraqa.md matraqa/
git diff --cached --quiet || git commit -m "matraqa: mail notes"
git push
echo Done — live in ~5 minutes.
pause
