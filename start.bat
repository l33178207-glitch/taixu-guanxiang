@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 py -3 -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto :failed
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if errorlevel 1 goto :failed
echo 浏览器访问 http://127.0.0.1:8000
".venv\Scripts\python.exe" -X utf8 -B run.py --host 127.0.0.1 --port 8000
if errorlevel 1 goto :failed
exit /b 0
:failed
echo 启动失败，请确认已安装 Python 3.11 或以上，并检查端口和依赖。
pause
exit /b 1
