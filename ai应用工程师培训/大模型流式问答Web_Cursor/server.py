"""多模态流式问答。

OpenAI 兼容的 /chat/completions。DeepSeek 的思考模式、多轮重发和图片块
按官方文档实现。密钥只从本目录 .env 或请求体读取，不写进页面。
"""
import json
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from openai import APIError, OpenAI
from pydantic import BaseModel, Field
from starlette.concurrency import iterate_in_threadpool

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"

# 地址和模型名来自各厂商公开的 OpenAI 兼容文档。模型 ID 会更新，页面里可以改。
PROVIDERS = [
    {"id": "DeepSeek", "base_url": "https://api.deepseek.com", "model": "deepseek-flash"},
    {"id": "Kimi", "base_url": "https://api.moonshot.cn/v1", "model": "kimi-k3.1-pro"},
    {"id": "GLM", "base_url": "https://open.bigmodel.cn/api/paas/v4", "model": "glm-5.3"},
    {"id": "Qwen", "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model": "qwen-plus"},
    {"id": "Minimax", "base_url": "https://api.minimaxi.com/v1", "model": "MiniMax-M2.5"},
    {"id": "Step", "base_url": "https://api.stepfun.com/v1", "model": "step-2-16k"},
    {"id": "Mimo", "base_url": "https://api.xiaomimimo.com/v1", "model": "mimo-v2.6-pro"},
    {"id": "Longcat", "base_url": "https://api.longcat.chat/openai/v1", "model": "LongCat-2.5"},
    {"id": "doubao", "base_url": "https://ark.cn-beijing.volces.com/api/v3", "model": "doubao-seed-1-6"},
    {"id": "ERNIE", "base_url": "https://qianfan.baidubce.com/v2", "model": "ernie-4.5-turbo-128k"},
    {"id": "Claude", "base_url": "https://api.anthropic.com/v1", "model": "claude-sonnet-4-5"},
    {"id": "GPT", "base_url": "https://api.openai.com/v1", "model": "gpt-4.1"},
    {
        "id": "Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-4-hydrogen",
    },
    {"id": "Grok", "base_url": "https://api.x.ai/v1", "model": "grok-4"},
    {"id": "MuseSpark", "base_url": "https://api.meta.ai/v1", "model": "muse-spark-1.3"},
    {"id": "Minstral", "base_url": "https://api.mistral.ai/v1", "model": "mistral-large-latest"},
    {"id": "自定义", "base_url": "", "model": ""},
]

IMAGE_ONLY_TEXT = "请描述这张图片。"


class ImageIn(BaseModel):
    url: str


class MessageIn(BaseModel):
    role: str
    text: str = ""
    images: list[ImageIn] = Field(default_factory=list)
    reasoning: str = ""


class ChatIn(BaseModel):
    messages: list[MessageIn]
    base_url: str
    model: str
    api_key: str = ""
    provider: str = "DeepSeek"
    thinking: bool = True


class TestIn(BaseModel):
    base_url: str
    model: str
    api_key: str = ""
    provider: str = "DeepSeek"


app = FastAPI(title="多模态流式问答")


def load_deepseek_key() -> str:
    for name in ("DEEPSEEK_API_KEY", "DEEPSEEK_API_CODE_KEY"):
        value = os.environ.get(name, "").strip()
        if value:
            return value
    path = ROOT / ".env"
    if not path.is_file():
        return ""
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, value = line.split("=", 1)
            if key.strip() in {"DEEPSEEK_API_KEY", "DEEPSEEK_API_CODE_KEY"}:
                return value.strip().strip('"').strip("'")
        elif line.startswith("sk-"):
            return line
    return ""


def resolve_key(provider: str, base_url: str, api_key: str) -> str:
    key = (api_key or "").strip()
    if key:
        return key
    if provider == "DeepSeek" or "api.deepseek.com" in (base_url or ""):
        return load_deepseek_key()
    return ""


def is_deepseek(base_url: str) -> bool:
    return "api.deepseek.com" in (base_url or "")


def public_error(exc: Exception, key: str) -> str:
    text = str(exc)
    if key:
        text = text.replace(key, "***")
    return text


def user_content(message: MessageIn):
    images = [item.url.strip() for item in message.images if item.url.strip()]
    text = (message.text or "").strip()
    if images and not text:
        text = IMAGE_ONLY_TEXT
    if not images:
        return text
    parts = []
    if text:
        parts.append({"type": "text", "text": text})
    for url in images:
        parts.append({"type": "image_url", "image_url": {"url": url}})
    return parts


def to_api_messages(messages: list[MessageIn]) -> list[dict]:
    api_messages = []
    for message in messages:
        if message.role == "user":
            api_messages.append({"role": "user", "content": user_content(message)})
        elif message.role == "assistant":
            item = {"role": "assistant", "content": message.text or ""}
            if message.reasoning:
                item["reasoning_content"] = message.reasoning
            api_messages.append(item)
    return api_messages


def thinking_kwargs(base_url: str, enabled: bool) -> dict:
    if not is_deepseek(base_url):
        return {}
    if enabled:
        return {
            "reasoning_effort": "high",
            "extra_body": {"thinking": {"type": "enabled"}},
        }
    return {"extra_body": {"thinking": {"type": "disabled"}}}


def delta_field(delta, name: str) -> str:
    value = getattr(delta, name, None)
    if isinstance(value, str) and value:
        return value
    extra = getattr(delta, "model_extra", None) or {}
    value = extra.get(name)
    return value if isinstance(value, str) else ""


def sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def make_client(base_url: str, api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key, base_url=base_url.rstrip("/"), timeout=120)


@app.get("/api/providers")
def providers():
    return {
        "providers": PROVIDERS,
        "deepseek_key_ready": bool(load_deepseek_key()),
    }


@app.post("/api/test")
def test_connection(body: TestIn):
    base_url = body.base_url.strip()
    model = body.model.strip()
    if not base_url or not model:
        return {"ok": False, "message": "请填写 URL 和 ModelName。"}
    key = resolve_key(body.provider, base_url, body.api_key)
    if not key:
        return {"ok": False, "message": "没有 API Key。DeepSeek 可以留空，使用本目录 .env。"}
    try:
        client = make_client(base_url, key)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "回复ok"}],
            stream=False,
            max_tokens=16,
            **thinking_kwargs(base_url, False),
        )
        reply = (response.choices[0].message.content or "").strip()
        return {"ok": True, "message": reply or "连接成功，模型没有返回正文。"}
    except APIError as exc:
        return {"ok": False, "message": public_error(exc, key)}
    except Exception as exc:
        return {"ok": False, "message": public_error(exc, key)}


@app.post("/api/chat")
def chat(body: ChatIn):
    base_url = body.base_url.strip()
    model = body.model.strip()
    key = resolve_key(body.provider, base_url, body.api_key)

    def generate():
        if not base_url or not model:
            yield sse({"type": "error", "message": "请先在设置里填写 URL 和 ModelName。"})
            return
        if not key:
            yield sse({"type": "error", "message": "没有 API Key。DeepSeek 可以留空，使用本目录 .env。"})
            return
        if not body.messages:
            yield sse({"type": "error", "message": "没有消息。"})
            return
        try:
            client = make_client(base_url, key)
            stream = client.chat.completions.create(
                model=model,
                messages=to_api_messages(body.messages),
                stream=True,
                **thinking_kwargs(base_url, body.thinking),
            )
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                reasoning = delta_field(delta, "reasoning_content")
                content = delta_field(delta, "content")
                if reasoning:
                    yield sse({"type": "reasoning", "delta": reasoning})
                if content:
                    yield sse({"type": "content", "delta": content})
            yield sse({"type": "done"})
        except APIError as exc:
            yield sse({"type": "error", "message": public_error(exc, key)})
        except Exception as exc:
            yield sse({"type": "error", "message": public_error(exc, key)})

    return StreamingResponse(
        iterate_in_threadpool(generate()),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8766)
