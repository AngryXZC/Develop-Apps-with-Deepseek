"""FastAPI 入口：静态页面 + 配置接口 + 流式问答接口 + 连接测试接口。"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import load_defaults
from .llm import stream_chat, test_connection
from .models import ChatRequest, TestConnectionRequest
from .presets import PRESETS

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="多模态流式问答", version=__version__, docs_url="/api/docs", redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/config")
async def get_config() -> JSONResponse:
    """返回内置预设与 .env 中的默认配置。"""
    defaults = load_defaults()
    return JSONResponse({"presets": PRESETS, "defaults": defaults, "version": __version__})


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post("/api/test")
async def api_test_connection(payload: TestConnectionRequest) -> JSONResponse:
    result = await test_connection(payload)
    return JSONResponse(result, status_code=200 if result.get("ok") else 400)


@app.post("/api/chat")
async def api_chat(payload: ChatRequest) -> StreamingResponse:
    """SSE 流式响应：delta / done / error 三类事件。"""

    async def event_source():
        iterator = stream_chat(payload).__aiter__()
        while True:
            try:
                event = await asyncio.wait_for(iterator.__anext__(), timeout=20.0)
            except StopAsyncIteration:
                break
            except asyncio.TimeoutError:
                # 长思考过程中的心跳，避免中间代理断开连接
                yield ": keepalive\n\n"
                continue
            except Exception as exc:  # noqa: BLE001
                yield (
                    "event: error\ndata: "
                    + json.dumps({"message": str(exc)}, ensure_ascii=False)
                    + "\n\n"
                )
                break
            event_type = event.get("type", "delta")
            yield f"event: {event_type}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
