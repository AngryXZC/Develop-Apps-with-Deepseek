@echo off
cd /d "%~dp0"
if not defined PORT set PORT=8000
echo 启动多模态流式问答: http://127.0.0.1:%PORT%
python -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%
pause
