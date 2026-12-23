@echo off
cd /d "%~dp0"
echo SkillMizan is starting. The page opens in about 30 seconds.
echo Keep this window open while you use the site.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for ($i=0; $i -lt 60; $i++) { try { Invoke-WebRequest http://localhost:8100/ -UseBasicParsing -TimeoutSec 2 | Out-Null; Start-Process http://localhost:8100/; break } catch { Start-Sleep 2 } }"
"%USERPROFILE%\.venvs\skillmizan\Scripts\python.exe" -m app.main
pause
