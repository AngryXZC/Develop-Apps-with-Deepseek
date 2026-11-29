from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, AsyncIterator

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
ENV_FILE = BASE_DIR / ".env"

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------


def load_env() -> dict[str, str]:
    """读取 .env。兼容两种写法：KEY=value，以及文件里只有一个裸 Key。"""
    env: dict[str, str] = {}
    if not ENV_FILE.exists():
        return env
    raw = ENV_FILE.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return env
    if "=" not in raw:
        env["DEEPSEEK_API_KEY"] = raw.strip().strip('"').strip("'")
        return env
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


ENV = load_env()
ENV_KEY = (
    ENV.get("DEEPSEEK_API_KEY")
    or ENV.get("DEEPSEEK_KEY")
    or ENV.get("OPENAI_API_KEY")
    or ""
).strip()

# 各厂商默认配置。URL / Model 都可在页面「设置」里改。
PROVIDERS: list[dict[str, Any]] = [
    {
        "id": "deepseek", "name": "DeepSeek",
        "url": "https://api.deepseek.com", "model": "deepseek-flash",
        "vision": True, "thinking": {"thinking": {"type": "enabled"}},
        "thinkingOff": {"thinking": {"type": "disabled"}}, "effort": True,
        "useEnvKey": True,
    },
    {
        "id": "kimi", "name": "Kimi",
        "url": "https://api.moonshot.cn/v1", "model": "kimi-latest",
        "vision": True, "thinking": None, "effort": False,
    },
    {
        "id": "glm", "name": "GLM",
        "url": "https://open.bigmodel.cn/api/paas/v4", "model": "glm-4.6",
        "vision": False, "thinking": {"thinking": {"type": "enabled"}},
        "thinkingOff": {"thinking": {"type": "disabled"}}, "effort": False,
    },
    {
        "id": "qwen", "name": "Qwen",
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model": "qwen-plus",
        "vision": True, "thinking": {"enable_thinking": True},
        "thinkingOff": {"enable_thinking": False}, "effort": False,
    },
    {
        "id": "minimax", "name": "Minimax",
        "url": "https://api.minimax.chat/v1", "model": "MiniMax-Text-01",
        "vision": False, "thinking": None, "effort": False,
    },
    {
        "id": "step", "name": "Step",
        "url": "https://api.stepfun.com/v1", "model": "step-2-16k",
        "vision": True, "thinking": None, "effort": False,
    },
    {
        "id": "mimo", "name": "Mimo",
        "url": "https://api.xiaomimimo.com/v1", "model": "mimo-v2-flash",
        "vision": False, "thinking": None, "effort": False,
    },
    {
        "id": "longcat", "name": "Longcat",
        "url": "https://api.longcat.chat/openai/v1", "model": "LongCat-Flash-Chat",
        "vision": False, "thinking": None, "effort": False,
    },
    {
        "id": "doubao", "name": "doubao",
        "url": "https://ark.cn-beijing.volces.com/api/v3", "model": "doubao-seed-1-6-250615",
        "vision": True, "thinking": None, "effort": False,
    },
    {
        "id": "ernie", "name": "ERNIE",
        "url": "https://qianfan.baidubce.com/v2", "model": "ernie-4.5-turbo-128k",
        "vision": False, "thinking": None, "effort": False,
    },
    {
        "id": "claude", "name": "Claude",
        "url": "https://api.anthropic.com/v1", "model": "claude-sonnet-4-5",
        "vision": True, "thinking": None, "effort": False,
    },
    {
        "id": "gpt", "name": "GPT",
        "url": "https://api.openai.com/v1", "model": "gpt-5.1",
        "vision": True, "thinking": None, "effort": False,
    },
    {
        "id": "gemini", "name": "Gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai", "model": "gemini-2.5-pro",
        "vision": True, "thinking": None, "effort": False,
    },
    {
        "id": "grok", "name": "Grok",
        "url": "https://api.x.ai/v1", "model": "grok-4",
        "vision": True, "thinking": None, "effort": False,
    },
    {
        "id": "musespark", "name": "MuseSpark",
        "url": "https://api.musespark.ai/v1", "model": "musespark-chat",
        "vision": False, "thinking": None, "effort": False,
    },
    {
        "id": "mistral", "name": "Minstral",
        "url": "https://api.mistral.ai/v1", "model": "mistral-large-latest",
        "vision": False, "thinking": None, "effort": False,
    },
    {
        "id": "custom", "name": "自定义",
        "url": "", "model": "",
        "vision": True, "thinking": None, "effort": False,
    },
]

PROVIDER_MAP = {p["id"]: p for p in PROVIDERS}


def preset_of(provider_id: str) -> dict[str, Any]:
    return PROVIDER_MAP.get(provider_id, PROVIDER_MAP["custom"])


# ---------------------------------------------------------------------------
# FastAPI
# ---------------------------------------------------------------------------

app = FastAPI(title="大模型流式问答 Web", version="1.0.0")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/favicon.ico")
async def favicon() -> Response:
    return Response(status_code=204)


@app.get("/api/providers")
async def providers() -> JSONResponse:
    safe = []
    for p in PROVIDERS:
        q = dict(p)
        q.pop("thinking", None)
        q.pop("thinkingOff", None)
        q["hasEnvKey"] = bool(ENV_KEY) if p.get("useEnvKey") else False
        safe.append(q)
    return JSONResponse({"providers": safe})


def sse(obj: dict[str, Any]) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
async def chat(request: Request) -> StreamingResponse:
    body = await request.json()
    messages: list[dict[str, Any]] = body.get("messages") or []
    cfg: dict[str, Any] = body.get("config") or {}

    provider_id = (cfg.get("providerId") or "deepseek").strip()
    preset = preset_of(provider_id)
    base_url = (cfg.get("baseUrl") or preset.get("url") or "").strip().rstrip("/")
    model = (cfg.get("model") or preset.get("model") or "").strip()
    api_key = (cfg.get("apiKey") or "").strip()
    thinking = bool(cfg.get("thinking", True))
    effort = (cfg.get("effort") or "high").strip()

    if not api_key and preset.get("useEnvKey"):
        api_key = ENV_KEY

    if not base_url or not model:
        async def err_missing() -> AsyncIterator[str]:
            yield sse({"type": "error", "message": "缺少 Base URL 或 Model，请点击右上角「设置」配置。"})
            yield sse({"type": "done"})
        return StreamingResponse(err_missing(), media_type="text/event-stream")

    if not api_key:
        async def err_key() -> AsyncIterator[str]:
            yield sse({"type": "error", "message": "缺少 API Key，请在「设置」中填写。"})
            yield sse({"type": "done"})
        return StreamingResponse(err_key(), media_type="text/event-stream")

    payload: dict[str, Any] = {"model": model, "messages": messages, "stream": True}
    if preset.get("thinking"):
        if thinking:
            payload.update(preset["thinking"])
            if preset.get("effort"):
                payload["reasoning_effort"] = effort
        elif preset.get("thinkingOff"):
            # 显式关闭（DeepSeek 默认开启思考，必须传 disabled）
            payload.update(preset["thinkingOff"])
    # 不传 stream_options：部分 OpenAI 兼容服务会因未知字段直接 400，
    # 这里优先保证 17 家厂商的通用兼容性。

    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }

    async def gen() -> AsyncIterator[str]:
        started = time.time()
        try:
            timeout = httpx.Timeout(connect=20.0, read=300.0, write=30.0, pool=20.0)
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                async with client.stream("POST", url, json=payload, headers=headers) as resp:
                    if resp.status_code >= 400:
                        raw = await resp.aread()
                        detail = raw.decode("utf-8", "ignore")[:2000]
                        yield sse({
                            "type": "error",
                            "message": f"上游返回 {resp.status_code}：{detail}",
                        })
                        yield sse({"type": "done"})
                        return

                    async for line in resp.aiter_lines():
                        if await request.is_disconnected():
                            break
                        if not line:
                            continue
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if not data:
                            continue
                        if data == "[DONE]":
                            break
                        try:
                            obj = json.loads(data)
                        except json.JSONDecodeError:
                            continue

                        choices = obj.get("choices") or []
                        if not choices:
                            usage = obj.get("usage")
                            if usage:
                                yield sse({"type": "usage", "usage": usage})
                            continue

                        choice = choices[0]
                        delta = choice.get("delta") or {}
                        reasoning = delta.get("reasoning_content") or delta.get("reasoning") or ""
                        content = delta.get("content") or ""
                        if isinstance(content, list):
                            content = "".join(
                                part.get("text", "") for part in content if isinstance(part, dict)
                            )
                        if reasoning:
                            yield sse({"type": "reasoning", "text": reasoning})
                        if content:
                            yield sse({"type": "content", "text": content})
                        if choice.get("finish_reason"):
                            yield sse({"type": "finish", "reason": choice["finish_reason"]})
        except httpx.TimeoutException:
            yield sse({"type": "error", "message": "请求超时（上游 300s 内未返回）。"})
        except httpx.HTTPError as exc:
            yield sse({"type": "error", "message": f"网络错误：{exc}"})
        except Exception as exc:  # noqa: BLE001
            yield sse({"type": "error", "message": f"{type(exc).__name__}: {exc}"})
        finally:
            yield sse({"type": "elapsed", "ms": int((time.time() - started) * 1000)})
            yield sse({"type": "done"})

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/test")
async def test_connection(request: Request) -> JSONResponse:
    body = await request.json()
    provider_id = (body.get("providerId") or "").strip()
    preset = preset_of(provider_id)
    base_url = (body.get("baseUrl") or preset.get("url") or "").strip().rstrip("/")
    model = (body.get("model") or preset.get("model") or "").strip()
    api_key = (body.get("apiKey") or "").strip()

    if not api_key and preset.get("useEnvKey"):
        api_key = ENV_KEY

    if not base_url:
        return JSONResponse({"ok": False, "message": "请先填写 Base URL"})
    if not api_key:
        return JSONResponse({"ok": False, "message": "请先填写 API Key"})

    started = time.time()
    headers = {"Authorization": f"Bearer {api_key}"}
    timeout = httpx.Timeout(connect=15.0, read=30.0, write=15.0, pool=10.0)

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            models_url = f"{base_url}/models"
            try:
                r = await client.get(models_url, headers=headers)
                if r.status_code == 200:
                    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                    names = []
                    if isinstance(data, dict):
                        for item in (data.get("data") or [])[:5]:
                            if isinstance(item, dict) and item.get("id"):
                                names.append(item["id"])
                    suffix = f"，可用模型示例：{', '.join(names)}" if names else ""
                    return JSONResponse({
                        "ok": True,
                        "mode": "models",
                        "message": f"连接成功{suffix}",
                        "latency": int((time.time() - started) * 1000),
                    })
                if r.status_code in (401, 403):
                    return JSONResponse({
                        "ok": False,
                        "mode": "models",
                        "message": f"鉴权失败（HTTP {r.status_code}），API Key 可能不正确",
                        "latency": int((time.time() - started) * 1000),
                    })
            except Exception:  # noqa: BLE001
                pass

            payload = {
                "model": model,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 8,
                "stream": False,
            }
            r = await client.post(
                f"{base_url}/chat/completions",
                headers={**headers, "Content-Type": "application/json"},
                json=payload,
            )
            elapsed = int((time.time() - started) * 1000)
            if r.status_code == 200:
                return JSONResponse({
                    "ok": True, "mode": "chat",
                    "message": f"连接成功（对话接口可用，模型 {model}）",
                    "latency": elapsed,
                })
            return JSONResponse({
                "ok": False, "mode": "chat",
                "message": f"失败 HTTP {r.status_code}：{r.text[:400]}",
                "latency": elapsed,
            })
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({
            "ok": False, "mode": "error",
            "message": f"{type(exc).__name__}: {exc}",
            "latency": int((time.time() - started) * 1000),
        })


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8770"))
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")
