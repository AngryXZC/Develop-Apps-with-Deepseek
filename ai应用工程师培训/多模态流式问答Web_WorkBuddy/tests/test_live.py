"""真实 API Key 的端到端测试。

默认跳过；执行方式：
    RUN_LIVE_TESTS=1 pytest tests/test_live.py -v
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import struct
import zlib

import httpx
import pytest

from app.config import load_defaults

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1",
    reason="需要设置 RUN_LIVE_TESTS=1 才会调用真实大模型接口",
)

DEFAULTS = load_defaults()
BASE_CONFIG = {
    "provider": "deepseek",
    "base_url": DEFAULTS["base_url"],
    "model": DEFAULTS["model"],
    "api_key": DEFAULTS["api_key"],
    "api_style": "openai",
}


def _client():
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=__import__("app.main", fromlist=["app"]).app),
        base_url="http://test",
        timeout=180.0,
    )


async def _chat(messages, thinking=True):
    async with _client() as client:
        response = await client.post("/api/chat", json={
            **BASE_CONFIG, "thinking": thinking, "messages": messages,
        })
    assert response.status_code == 200
    reasoning, answer, errors = "", "", []
    event = "message"
    for line in response.text.splitlines():
        if line.startswith("event: "):
            event = line[7:].strip()
        elif line.startswith("data: "):
            data = json.loads(line[6:])
            if event == "delta":
                reasoning += data.get("reasoning", "")
                answer += data.get("content", "")
            elif event == "error":
                errors.append(data.get("message", ""))
    assert not errors, errors
    return reasoning, answer


def png_base64(width=64, height=64, rgb=(30, 180, 60)):
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    return base64.b64encode(png).decode()


def test_connection_with_real_key():
    async def run():
        async with _client() as client:
            ok = await client.post("/api/test", json=BASE_CONFIG)
            bad = await client.post("/api/test", json={**BASE_CONFIG, "api_key": "sk-invalid-key"})
        assert ok.status_code == 200 and ok.json()["ok"] is True
        assert bad.status_code == 400 and bad.json()["ok"] is False
        assert ok.json()["model"] == "deepseek-flash"

    asyncio.run(run())


def test_text_stream_with_thinking():
    reasoning, answer = asyncio.run(_chat([
        {"role": "user", "content": "9.11和9.8哪个大？只回答结论"}
    ]))
    assert reasoning.strip(), "思考模式应返回 reasoning_content"
    assert "9.8" in answer


def test_multi_turn_context():
    reasoning, answer = asyncio.run(_chat([
        {"role": "user", "content": "世界最高峰是什么？只回答名字"},
        {"role": "assistant", "content": "珠穆朗玛峰。"},
        {"role": "user", "content": "那第二高的山峰是什么？只回答名字"},
    ]))
    assert "乔戈里" in answer or "K2" in answer, answer


def test_image_from_base64():
    url = f"data:image/png;base64,{png_base64(rgb=(220, 30, 30))}"
    _, answer = asyncio.run(_chat([{
        "role": "user",
        "content": [
            {"type": "text", "text": "这张图片是什么颜色？一句话回答"},
            {"type": "image_url", "image_url": {"url": url}},
        ],
    }]))
    assert "红" in answer, answer


def test_image_from_url():
    _, answer = asyncio.run(_chat([{
        "role": "user",
        "content": [
            {"type": "text", "text": "一句话描述这张图片"},
            {"type": "image_url", "image_url": {
                "url": "https://www.baidu.com/img/flexible/logo/pc/result.png"
            }},
        ],
    }]))
    assert "百度" in answer, answer
