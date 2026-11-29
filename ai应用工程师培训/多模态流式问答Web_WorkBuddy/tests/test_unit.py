"""无需网络的单元测试：配置解析、预设、请求构造、SSE 解析、静态接口。"""

from __future__ import annotations

import asyncio
import base64
import tempfile
from pathlib import Path

import httpx

from app.config import load_defaults, parse_env_file
from app.llm import (
    _openai_delta,
    _parse_anthropic_sse,
    _parse_gemini_sse,
    build_request,
    to_anthropic_messages,
    to_gemini_contents,
    to_openai_messages,
)
from app.main import app
from app.models import ChatRequest, TestConnectionRequest as ConnectionTestRequest
from app.presets import PRESETS, get_preset


def test_env_bare_key_parsing():
    with tempfile.TemporaryDirectory(prefix="mmqa-env-test-") as folder:
        env = Path(folder) / ".env"
        env.write_text("# comment\nsk-abcdef123456\n", encoding="utf-8")
        assert parse_env_file(env)["DEEPSEEK_API_KEY"] == "sk-abcdef123456"

        env.write_text("DEEPSEEK_API_KEY='sk-quoted'\nDEEPSEEK_MODEL=custom-model\n", encoding="utf-8")
        parsed = parse_env_file(env)
        assert parsed["DEEPSEEK_API_KEY"] == "sk-quoted"
        assert parsed["DEEPSEEK_MODEL"] == "custom-model"


def test_defaults_use_flash_model():
    defaults = load_defaults()
    assert defaults["base_url"] == "https://api.deepseek.com"
    assert defaults["model"] == "deepseek-flash"
    assert defaults["api_key"].startswith("sk-")


def test_presets_complete_and_deepseek_defaults():
    names = [p["name"] for p in PRESETS]
    expected = [
        "DeepSeek", "Kimi", "GLM", "Qwen", "Minimax", "Step", "Mimo", "Longcat",
        "doubao", "ERNIE", "Claude", "GPT", "Gemini", "Grok", "MuseSpark", "Minstral", "自定义",
    ]
    assert names == expected
    deepseek = get_preset("deepseek")
    assert deepseek["base_url"] == "https://api.deepseek.com"
    assert deepseek["model"] == "deepseek-flash"
    assert deepseek["model"] not in ("deepseek-chat", "deepseek-reasoner")
    assert deepseek["thinking_params"]["thinking"] == {"type": "enabled"}


def test_build_openai_request_with_thinking_and_image():
    request = ChatRequest(
        provider="deepseek", api_key="sk-test", thinking=True,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": "图中是什么？"},
                {"type": "image_url", "image_url": {"url": "https://example.com/a.png"}},
            ],
        }],
    )
    url, headers, body = build_request(request)
    assert url == "https://api.deepseek.com/chat/completions"
    assert headers["Authorization"] == "Bearer sk-test"
    assert body["stream"] is True
    assert body["thinking"] == {"type": "enabled"}
    assert body["reasoning_effort"] == "high"
    assert body["messages"][0]["content"][1]["type"] == "image_url"

    # 关闭思考后不发送思考参数
    _, _, body_off = build_request(request, thinking=False)
    assert "thinking" not in body_off and "reasoning_effort" not in body_off


def test_build_request_without_messages_for_connection_test():
    request = ConnectionTestRequest(provider="deepseek", api_key="sk-test", model="deepseek-flash")
    _, _, body = build_request(request, thinking=False, stream=False)
    assert body["messages"] == [{"role": "user", "content": "ping"}]
    assert body["stream"] is False


def test_message_conversion_for_other_protocols():
    messages = [
        {"role": "system", "content": "简洁回答"},
        {"role": "user", "content": [
            {"type": "text", "text": "看图"},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
        ]},
    ]
    anthropic_converted, system = to_anthropic_messages(messages)
    assert system == "简洁回答"
    assert anthropic_converted[0]["content"][1]["source"]["type"] == "base64"

    gemini_converted, system2 = to_gemini_contents(messages)
    assert system2 == "简洁回答"
    assert "inline_data" in gemini_converted[0]["parts"][1]

    openai_converted = to_openai_messages(messages)
    assert openai_converted[1]["content"][1]["type"] == "image_url"


def test_sse_parsers():
    reasoning, content, finish = _openai_delta({
        "choices": [{"delta": {"reasoning_content": "思考", "content": "回答"}, "finish_reason": "stop"}]
    })
    assert (reasoning, content, finish) == ("思考", "回答", "stop")

    thinking, text, _, err = _parse_anthropic_sse("content_block_delta", {
        "type": "content_block_delta", "delta": {"type": "thinking_delta", "thinking": "想"}
    })
    assert thinking == "想" and text == "" and err is None

    thinking, text, _, err = _parse_gemini_sse({
        "candidates": [{"content": {"parts": [
            {"text": "内部推理", "thought": True}, {"text": "最终答案"}
        ]}}]
    })
    assert thinking == "内部推理" and text == "最终答案" and err is None


def test_base64_image_is_accepted():
    payload = base64.b64encode(b"fake-png-bytes").decode()
    request = ChatRequest(
        provider="deepseek", api_key="sk-test",
        messages=[{"role": "user", "content": [
            {"type": "text", "text": "描述"},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{payload}"}},
        ]}],
    )
    _, _, body = build_request(request)
    assert body["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_sync_endpoints_via_asgi():
    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            health = await client.get("/api/health")
            config = await client.get("/api/config")
            index = await client.get("/")
            assert health.status_code == 200 and health.json()["status"] == "ok"
            assert config.status_code == 200 and len(config.json()["presets"]) == 17
            assert index.status_code == 200 and "多模态流式问答" in index.text

    asyncio.run(run())
