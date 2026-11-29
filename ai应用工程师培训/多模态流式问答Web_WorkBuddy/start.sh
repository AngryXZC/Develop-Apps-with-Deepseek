#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
PORT="${PORT:-8007}"
echo "启动多模态流式问答： http://127.0.0.1:${PORT}"
exec python3 -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT}"
