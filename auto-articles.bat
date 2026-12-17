@echo off
REM DISABLED 2026-12-16 (Task Scheduler sadaaalarz-auto-articles off): the daily edition now runs ONLY in GitHub Actions (.github/workflows/auto-articles.yml). Running both made the PC clone diverge and its pushes fail.
chcp 65001 >nul
REM Daily 6:00 AM Montreal edition: scan press -> generate articles -> publish
set "ROOT=%~dp0"
set "LOG=%ROOT%auto-articles.log"
cd /d "%ROOT%"

echo ============================================================ >> "%LOG%"
echo [%DATE% %TIME%] auto-articles run started >> "%LOG%"
echo ============================================================ >> "%LOG%"

echo [%DATE% %TIME%] step: git pull >> "%LOG%"
git pull --rebase --autostash >> "%LOG%" 2>&1
echo [%DATE% %TIME%] git pull exit=%ERRORLEVEL% >> "%LOG%"

echo [%DATE% %TIME%] step: press_scan.py >> "%LOG%"
python "%ROOT%press_scan.py" >> "%LOG%" 2>&1
echo [%DATE% %TIME%] press_scan.py exit=%ERRORLEVEL% >> "%LOG%"

echo [%DATE% %TIME%] step: auto_articles.py >> "%LOG%"
python "%ROOT%auto_articles.py" >> "%LOG%" 2>&1
echo [%DATE% %TIME%] auto_articles.py exit=%ERRORLEVEL% >> "%LOG%"

echo [%DATE% %TIME%] step: build.py >> "%LOG%"
python "%ROOT%build.py" >> "%LOG%" 2>&1
echo [%DATE% %TIME%] build.py exit=%ERRORLEVEL% >> "%LOG%"

echo [%DATE% %TIME%] step: git add >> "%LOG%"
git add articles/ docs/ auto/ press/ >> "%LOG%" 2>&1
echo [%DATE% %TIME%] git add exit=%ERRORLEVEL% >> "%LOG%"

echo [%DATE% %TIME%] step: git commit >> "%LOG%"
git diff --cached --quiet || git commit -m "auto: daily edition" >> "%LOG%" 2>&1
echo [%DATE% %TIME%] git commit exit=%ERRORLEVEL% >> "%LOG%"

echo [%DATE% %TIME%] step: git push >> "%LOG%"
git push >> "%LOG%" 2>&1
echo [%DATE% %TIME%] git push exit=%ERRORLEVEL% >> "%LOG%"

echo [%DATE% %TIME%] auto-articles run finished >> "%LOG%"
exit /b 0
