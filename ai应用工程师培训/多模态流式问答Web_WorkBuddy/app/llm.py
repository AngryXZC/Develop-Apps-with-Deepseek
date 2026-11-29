"""OpenAI / Anthropic / Gemini 三种协议的请求构造与流式响应解析。

对外只暴露两个异步生成器/协程：
- ``stream_chat(request)``：异步迭代产出事件字典
- ``test_connection(request)``：发起一次极小的非流式请求用于校验 API Key
"""

from __future__ import annotations

import base64
import json
import re
import time
from typing import Any, AsyncIterator
from urllib.parse import quote

import httpx

from .presets import get_preset

TIMEOUT_SECONDS = 300
_REASONING_KEYS = ("reasoning_content", "reasoning", "thinking", "thought")


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def _split_data_url(url: str) -> tuple[str, str] | None:
    """把 data:image/png;base64,xxx 拆成 (mime, base64)；不是 data URL 返回 None。"""
    if not isinstance(url, str) or not url.startswith("data:"):
        return None
    match = re.match(r"^data:([^;,]+)?(;base64)?,(.*)$", url, flags=re.S)
    if not match:
        return None
    mime = match.group(1) or "image/png"
    payload = match.group(3)
    if match.group(2):
        return mime, payload
    # 非 base64 的 data URL，重新编码
    return mime, base64.b64encode(payload.encode("utf-8")).decode("ascii")


def _as_blocks(content: Any) -> list[dict[str, Any]]:
    """把字符串或内容块数组统一成内容块数组。"""
    if isinstance(content, str):
        return [{"type": "text", "text": content}] if content else []
    if isinstance(content, list):
        return [b for b in content if isinstance(b, dict)]
    return []


def _blocks_to_text(content: Any) -> str:
    """提取文本（多模态历史消息回传时图片剥离，避免上下文膨胀）。"""
    if isinstance(content, str):
        return content
    parts = []
    for block in _as_blocks(content):
        if block.get("type") == "text" and block.get("text"):
            parts.append(str(block["text"]))
        elif block.get("type") == "image_url":
            parts.append("[图片]")
    return "\n".join(parts)


def _resolve_config(provider: str, base_url: str, model: str, api_style: str) -> tuple[str, str, str, dict]:
    preset = get_preset(provider)
    resolved_url = (base_url or preset["base_url"]).strip()
    resolved_model = (model or preset["model"]).strip()
    resolved_style = api_style or preset["api_style"]
    return resolved_url, resolved_model, resolved_style, preset


def _thinking_params(preset: dict, override: dict[str, Any] | None, thinking: bool) -> dict[str, Any]:
    if not thinking:
        return {}
    if override is not None:
        return dict(override)
    return dict(preset.get("thinking_params") or {})


# ---------------------------------------------------------------------------
# 消息格式转换
# ---------------------------------------------------------------------------
def to_openai_messages(messages: list[dict[str, Any]], vision: bool = True) -> list[dict[str, Any]]:
    """OpenAI 风格：原样保留文本块与 image_url 块。"""
    result = []
    for message in messages:
        role = message["role"]
        content = message.get("content")
        if role == "assistant":
            # reasoning_content 无需回传（无 tools 请求下 API 会忽略）
            result.append({"role": "assistant", "content": _blocks_to_text(content)})
            continue
        if isinstance(content, str) or not vision:
            result.append({"role": role, "content": _blocks_to_text(content)})
            continue
        blocks: list[dict[str, Any]] = []
        for block in _as_blocks(content):
            if block.get("type") == "text" and block.get("text"):
                blocks.append({"type": "text", "text": str(block["text"])})
            elif block.get("type") == "image_url":
                url = (block.get("image_url") or {}).get("url")
                if url:
                    entry: dict[str, Any] = {"url": url}
                    if block["image_url"].get("detail"):
                        entry["detail"] = block["image_url"]["detail"]
                    blocks.append({"type": "image_url", "image_url": entry})
        if not blocks:
            blocks = [{"type": "text", "text": ""}]
        result.append({"role": role, "content": blocks})
    return result


def to_anthropic_messages(
    messages: list[dict[str, Any]], vision: bool = True
) -> tuple[list[dict[str, Any]], str]:
    """Anthropic Messages 风格：system 单独提取，图片转成 image source。"""
    system_texts: list[str] = []
    converted: list[dict[str, Any]] = []
    for message in messages:
        role = message["role"]
        if role == "system":
            system_texts.append(_blocks_to_text(message.get("content")))
            continue
        blocks: list[dict[str, Any]] = []
        for block in _as_blocks(message.get("content")):
            if block.get("type") == "text" and block.get("text"):
                blocks.append({"type": "text", "text": str(block["text"])})
            elif block.get("type") == "image_url" and vision:
                url = (block.get("image_url") or {}).get("url") or ""
                data_url = _split_data_url(url)
                if data_url:
                    mime, b64 = data_url
                    blocks.append(
                        {"type": "image", "source": {"type": "base64", "media_type": mime, "data": b64}}
                    )
                elif url.startswith(("http://", "https://")):
                    blocks.append({"type": "image", "source": {"type": "url", "url": url}})
        if not blocks:
            if role == "assistant":
                continue
            blocks = [{"type": "text", "text": ""}]
        converted.append({"role": role, "content": blocks})

    # Anthropic 要求 role 交替，合并相邻的同角色消息
    merged: list[dict[str, Any]] = []
    for item in converted:
        if merged and merged[-1]["role"] == item["role"]:
            merged[-1]["content"].extend(item["content"])
        else:
            merged.append(item)
    return merged, "\n".join(system_texts)


def to_gemini_contents(messages: list[dict[str, Any]], vision: bool = True) -> tuple[list[dict[str, Any]], str]:
    """Gemini generateContent 风格：user/model 角色 + parts。"""
    system_texts: list[str] = []
    contents: list[dict[str, Any]] = []
    for message in messages:
        role = message["role"]
        if role == "system":
            system_texts.append(_blocks_to_text(message.get("content")))
            continue
        parts: list[dict[str, Any]] = []
        for block in _as_blocks(message.get("content")):
            if block.get("type") == "text" and block.get("text"):
                parts.append({"text": str(block["text"])})
            elif block.get("type") == "image_url" and vision:
                url = (block.get("image_url") or {}).get("url") or ""
                data_url = _split_data_url(url)
                if data_url:
                    mime, b64 = data_url
                    parts.append({"inline_data": {"mime_type": mime, "data": b64}})
                elif url.startswith(("http://", "https://")):
                    parts.append({"file_data": {"file_uri": url}})
        if not parts:
            if role == "assistant":
                continue
            parts = [{"text": ""}]
        contents.append({"role": "user" if role == "user" else "model", "parts": parts})

    merged: list[dict[str, Any]] = []
    for item in contents:
        if merged and merged[-1]["role"] == item["role"]:
            merged[-1]["parts"].extend(item["parts"])
        else:
            merged.append(item)
    return merged, "\n".join(system_texts)


# ---------------------------------------------------------------------------
# 请求构造
# ---------------------------------------------------------------------------
def build_request(request: Any, thinking: bool | None = None, stream: bool = True) -> tuple[str, dict, dict]:
    """根据 api_style 构造 (完整 URL, headers, body)。"""
    base_url, model, style, preset = _resolve_config(
        request.provider, request.base_url, request.model, request.api_style
    )
    if not base_url:
        raise ValueError("请先在设置中填写接口地址（URL）")
    if not model:
        raise ValueError("请先在设置中填写模型名称（ModelName）")
    if not request.api_key:
        raise ValueError("请先在设置中填写 API Key")

    use_thinking = getattr(request, "thinking", True) if thinking is None else thinking
    extra = _thinking_params(preset, getattr(request, "thinking_params", None), use_thinking)
    # 测试连接请求不带 messages，用最小探针消息
    messages = getattr(request, "messages", None) or [{"role": "user", "content": "ping"}]

    if style == "anthropic":
        url = base_url.rstrip("/") + "/messages"
        headers = {
            "x-api-key": request.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        converted, system = to_anthropic_messages(messages, preset["vision"])
        body: dict[str, Any] = {
            "model": model,
            "messages": converted,
            "max_tokens": max(4096, int(extra.get("budget_tokens") or 0) + 256),
            "stream": stream,
        }
        if system:
            body["system"] = system
        if use_thinking:
            body["thinking"] = {
                "type": "enabled",
                "budget_tokens": int(extra.get("budget_tokens") or 2048),
            }
        return url, headers, body

    if style == "gemini":
        action = "streamGenerateContent?alt=sse" if stream else "generateContent"
        url = f"{base_url.rstrip('/')}/models/{quote(model, safe='')}:{action}"
        headers = {"x-goog-api-key": request.api_key, "Content-Type": "application/json"}
        contents, system = to_gemini_contents(messages, preset["vision"])
        generation_config: dict[str, Any] = {}
        if use_thinking:
            budget = extra.get("thinkingBudget", extra.get("thinking_budget", 2048))
            generation_config["thinkingConfig"] = {"thinkingBudget": int(budget)}
        body = {"contents": contents}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if generation_config:
            body["generationConfig"] = generation_config
        return url, headers, body

    # 默认：OpenAI Chat Completions
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {request.api_key}", "Content-Type": "application/json"}
    body = {
        "model": model,
        "messages": to_openai_messages(messages, preset["vision"]),
        "stream": stream,
    }
    body.update(extra)
    return url, headers, body


# ---------------------------------------------------------------------------
# 响应解析
# ---------------------------------------------------------------------------
def _pick_reasoning(delta: dict[str, Any]) -> str:
    for key in _REASONING_KEYS:
        value = delta.get(key)
        if isinstance(value, str) and value:
            return value
        if isinstance(value, dict):
            for subkey in ("content", "text", "thinking"):
                if isinstance(value.get(subkey), str):
                    return value[subkey]
    return ""


def _openai_delta(data: dict[str, Any]) -> tuple[str, str, str | None]:
    choices = data.get("choices") or []
    if not choices:
        return "", "", None
    choice = choices[0]
    delta = choice.get("delta") or choice.get("message") or {}
    content = delta.get("content")
    if not isinstance(content, str):
        content = ""
    return _pick_reasoning(delta), content, choice.get("finish_reason")


def _parse_openai_sse(data: dict[str, Any]) -> tuple[str, str, str | None]:
    return _openai_delta(data)


def _parse_anthropic_sse(event: str, data: dict[str, Any]) -> tuple[str, str, str | None, str | None]:
    """返回 (thinking, content, finish_reason, error_message)。"""
    if event == "error" or data.get("type") == "error":
        error = data.get("error") or {}
        return "", "", None, error.get("message") if isinstance(error, dict) else str(error)
    dtype = data.get("type")
    delta = data.get("delta") or {}
    if dtype == "content_block_delta":
        delta_type = delta.get("type")
        if delta_type == "thinking_delta":
            return str(delta.get("thinking") or ""), "", None, None
        if delta_type == "text_delta":
            return "", str(delta.get("text") or ""), None, None
    if dtype == "message_delta":
        return "", "", str(delta.get("stop_reason") or ""), None
    return "", "", None, None


def _parse_gemini_sse(data: dict[str, Any]) -> tuple[str, str, str | None, str | None]:
    if data.get("error"):
        error = data["error"]
        return "", "", None, error.get("message") if isinstance(error, dict) else str(error)
    thinking_parts: list[str] = []
    content_parts: list[str] = []
    finish_reason = None
    for candidate in data.get("candidates") or []:
        if candidate.get("finishReason"):
            finish_reason = str(candidate["finishReason"])
        for part in (candidate.get("content") or {}).get("parts") or []:
            text = part.get("text")
            if not isinstance(text, str) or not text:
                continue
            if part.get("thought") or part.get("isThought"):
                thinking_parts.append(text)
            else:
                content_parts.append(text)
    return "".join(thinking_parts), "".join(content_parts), finish_reason, None


def _error_from_body(status_code: int, text: str) -> str:
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                message = err.get("message") or err.get("type") or ""
                code = err.get("code") or ""
                suffix = f" [{code}]" if code and str(code) not in str(message) else ""
                return f"HTTP {status_code}：{message}{suffix}"
            if isinstance(err, str):
                return f"HTTP {status_code}：{err}"
            if data.get("message"):
                return f"HTTP {status_code}：{data['message']}"
    except (ValueError, TypeError):
        pass
    snippet = text.strip().replace("\n", " ")[:300]
    return f"HTTP {status_code}：{snippet or '请求失败'}"


# ---------------------------------------------------------------------------
# 流式 chat
# ---------------------------------------------------------------------------
async def stream_chat(request: Any) -> AsyncIterator[dict[str, Any]]:
    """产出 {'type': 'delta'|'done'|'error', ...} 事件。"""
    try:
        url, headers, body = build_request(request, stream=True)
    except ValueError as exc:
        yield {"type": "error", "message": str(exc)}
        return

    style = _resolve_config(
        request.provider, request.base_url, request.model, request.api_style
    )[2]
    emitted = False
    usage: dict[str, Any] = {}

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(TIMEOUT_SECONDS, connect=20.0),
                                     follow_redirects=True) as client:
            async with client.stream("POST", url, headers=headers, json=body) as response:
                if response.status_code != 200:
                    text = await response.aread()
                    yield {"type": "error", "message": _error_from_body(
                        response.status_code, text.decode("utf-8", errors="replace")
                    )}
                    return

                content_type = response.headers.get("content-type", "")
                if "text/event-stream" not in content_type:
                    # 部分兼容服务忽略 stream 参数，退回非流式解析
                    raw = await response.aread()
                    try:
                        data = json.loads(raw.decode("utf-8", errors="replace"))
                    except ValueError:
                        yield {"type": "error", "message": "服务返回的既不是 SSE 也不是合法 JSON"}
                        return
                    if style == "gemini":
                        reasoning, content, _, err = _parse_gemini_sse(data)
                        usage = data.get("usageMetadata") or {}
                    elif style == "anthropic":
                        reasoning = "".join(
                            b.get("thinking", "") for b in data.get("content", [])
                            if b.get("type") == "thinking"
                        )
                        content = "".join(
                            b.get("text", "") for b in data.get("content", [])
                            if b.get("type") == "text"
                        )
                        err = None
                        usage = data.get("usage") or {}
                    else:
                        message = (data.get("choices") or [{}])[0].get("message") or {}
                        reasoning, content = _pick_reasoning(message), message.get("content") or ""
                        err = None
                        usage = data.get("usage") or {}
                    if err:
                        yield {"type": "error", "message": err}
                    else:
                        if reasoning:
                            yield {"type": "delta", "reasoning": reasoning, "content": ""}
                        if content:
                            yield {"type": "delta", "reasoning": "", "content": content}
                        yield {"type": "done", "usage": usage}
                    return

                # 标准 SSE 流
                event_name = "message"
                buffer: list[str] = []
                async for line in response.aiter_lines():
                    if line == "":
                        if not buffer:
                            continue
                        data_text = "\n".join(buffer)
                        buffer.clear()
                        if data_text.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_text)
                        except ValueError:
                            continue
                        if style == "anthropic":
                            reasoning, content, finish, err = _parse_anthropic_sse(event_name, data)
                            if data.get("type") == "message_delta":
                                usage.update(data.get("usage") or {})
                        elif style == "gemini":
                            reasoning, content, finish, err = _parse_gemini_sse(data)
                            usage.update(data.get("usageMetadata") or {})
                        else:
                            reasoning, content, finish = _parse_openai_sse(data)
                            err = None
                            usage.update(data.get("usage") or {})
                        event_name = "message"
                        if err:
                            yield {"type": "error", "message": err}
                            return
                        if reasoning or content:
                            emitted = True
                            yield {"type": "delta", "reasoning": reasoning, "content": content}
                        continue

                    if line.startswith("event:"):
                        event_name = line[6:].strip()
                    elif line.startswith("data:"):
                        buffer.append(line[5:].lstrip())

            if not emitted:
                yield {"type": "error", "message": "模型未返回任何内容，请检查模型名称或思考参数"}
            else:
                yield {"type": "done", "usage": usage}

    except httpx.HTTPError as exc:
        yield {"type": "error", "message": f"网络请求失败：{exc}"}
    except Exception as exc:  # noqa: BLE001 - 保证任何异常都以 SSE 错误事件返回
        yield {"type": "error", "message": f"服务内部错误：{exc}"}


# ---------------------------------------------------------------------------
# 测试连接
# ---------------------------------------------------------------------------
async def test_connection(request: Any) -> dict[str, Any]:
    """发送最小化请求验证 API Key；思考模式关闭以加快测试。"""
    started = time.perf_counter()
    try:
        url, headers, body = build_request(request, thinking=False, stream=False)
    except ValueError as exc:
        return {"ok": False, "message": str(exc), "latency_ms": 0}

    style = _resolve_config(request.provider, request.base_url, request.model, request.api_style)[2]
    if style == "anthropic":
        body["max_tokens"] = 16
    elif style == "openai":
        body["max_tokens"] = 16

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=15.0),
                                     follow_redirects=True) as client:
            response = await client.post(url, headers=headers, json=body)
        latency = int((time.perf_counter() - started) * 1000)
        if response.status_code in (200, 201):
            data = response.json()
            model = data.get("model") if isinstance(data, dict) else None
            return {
                "ok": True,
                "message": "连接成功，API Key 与模型配置有效。",
                "latency_ms": latency,
                "model": model or body.get("model", ""),
            }
        return {
            "ok": False,
            "message": _error_from_body(response.status_code, response.text),
            "latency_ms": latency,
        }
    except httpx.HTTPError as exc:
        return {"ok": False, "message": f"网络请求失败：{exc}",
                "latency_ms": int((time.perf_counter() - started) * 1000)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": f"测试失败：{exc}",
                "latency_ms": int((time.perf_counter() - started) * 1000)}
