"""DeepSeek 多轮对话页面。

调用方式与 deepseek_image_QA.py 相同：OpenAI 兼容接口，
base_url 为 https://api.deepseek.com，密钥是环境变量 DEEPSEEK_API_CODE_KEY。
聊天接口无状态，每次把 gr.State 里的完整 messages 重发。
不传 tools，因此按官方思考模式文档，历史里的 reasoning_content 不会进入下一轮上下文。
气泡仍单独展示思考过程。

运行：
  conda activate ai_code
  python ai应用工程师培训/deepseek_chat_ui.py
浏览器打开 http://127.0.0.1:7861
"""
import base64
import os
from pathlib import Path
from urllib.request import getproxies

# macOS 的系统代理不会自动带上「不走代理」的地址。
# Gradio 启动时要访问 127.0.0.1 做自检，这个请求若走进代理会得到 503。
_system_proxies = getproxies()
if _system_proxies.get("http"):
    os.environ.setdefault("HTTP_PROXY", _system_proxies["http"])
    os.environ.setdefault("http_proxy", _system_proxies["http"])
if _system_proxies.get("https"):
    os.environ.setdefault("HTTPS_PROXY", _system_proxies["https"])
    os.environ.setdefault("https_proxy", _system_proxies["https"])
_bypass = [p.strip() for p in os.environ.get("NO_PROXY", "").split(",") if p.strip()]
for _host in ("localhost", "127.0.0.1", "::1"):
    if _host not in _bypass:
        _bypass.append(_host)
os.environ["NO_PROXY"] = os.environ["no_proxy"] = ",".join(_bypass)

import gradio as gr
from openai import APIError, OpenAI

BASE_URL = "https://api.deepseek.com"
VISION_MODEL = "deepseek-flash"
IMAGE_ONLY_TEXT = "请描述这张图片。"
NO_VISION_NOTE = (
    "deepseek-v4-pro 不支持图像理解。"
    "这条消息带了图片，或当前对话历史里已经有图片。"
    "请改用 deepseek-flash，或清空对话后只用文字。"
)
BAD_FILE_NOTE = "这个页面只发送图片。请换成 png、jpg、jpeg、gif 或 webp。"
MISSING_KEY_NOTE = "没有读到环境变量 DEEPSEEK_API_CODE_KEY。"

IMAGE_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
}

client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_CODE_KEY"),
    base_url=BASE_URL,
)


def to_data_url(image_path: Path) -> str:
    mime = IMAGE_MIME[image_path.suffix.lower()]
    encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return f"data:{mime};base64,{encoded}"


def file_paths(message: dict | None) -> list[str]:
    if not message:
        return []
    paths = []
    for item in message.get("files") or []:
        if isinstance(item, str):
            paths.append(item)
        elif isinstance(item, dict) and item.get("path"):
            paths.append(item["path"])
    return paths


def history_has_image(messages: list) -> bool:
    for message in messages:
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if isinstance(part, dict) and part.get("type") == "image_url":
                return True
    return False


def display_user(text: str, paths: list[str]) -> dict:
    shown = text or (IMAGE_ONLY_TEXT if paths else "")
    if not paths:
        return {"role": "user", "content": shown}
    parts: list = [{"path": path} for path in paths]
    if shown:
        parts.append(shown)
    return {"role": "user", "content": parts}


def api_user(text: str, paths: list[str]) -> dict:
    shown = text or (IMAGE_ONLY_TEXT if paths else "")
    if not paths:
        return {"role": "user", "content": shown}
    parts = []
    if shown:
        parts.append({"type": "text", "text": shown})
    for path in paths:
        parts.append(
            {
                "type": "image_url",
                "image_url": {"url": to_data_url(Path(path))},
            }
        )
    return {"role": "user", "content": parts}


def bubble(reasoning: str, content: str) -> str:
    if reasoning and content:
        return f"**思考**\n\n{reasoning}\n\n---\n\n{content}"
    if reasoning:
        return f"**思考**\n\n{reasoning}"
    return content


def delta_field(delta, name: str) -> str:
    value = getattr(delta, name, None)
    if isinstance(value, str) and value:
        return value
    extra = getattr(delta, "model_extra", None) or {}
    value = extra.get(name)
    return value if isinstance(value, str) else ""


def error_text(exc: Exception) -> str:
    body = getattr(exc, "body", None)
    if body:
        return f"请求失败：{exc}\n{body}"
    return f"请求失败：{exc}"


def respond(message, chat, api_messages, model, thinking):
    chat = list(chat or [])
    api_messages = list(api_messages or [])
    text = ((message or {}).get("text") or "").strip()
    paths = file_paths(message)
    if not text and not paths:
        yield chat, api_messages
        return

    unsupported = [path for path in paths if Path(path).suffix.lower() not in IMAGE_MIME]
    if unsupported:
        chat = chat + [
            display_user(text, paths),
            {"role": "assistant", "content": BAD_FILE_NOTE},
        ]
        yield chat, api_messages
        return

    if model != VISION_MODEL and (paths or history_has_image(api_messages)):
        chat = chat + [
            display_user(text, paths),
            {"role": "assistant", "content": NO_VISION_NOTE},
        ]
        yield chat, api_messages
        return

    if not os.environ.get("DEEPSEEK_API_CODE_KEY"):
        chat = chat + [
            display_user(text, paths),
            {"role": "assistant", "content": MISSING_KEY_NOTE},
        ]
        yield chat, api_messages
        return

    user_message = api_user(text, paths)
    request_messages = api_messages + [user_message]
    shown = chat + [display_user(text, paths), {"role": "assistant", "content": ""}]
    yield shown, api_messages

    thinking_on = thinking == "enabled"
    kwargs = {
        "model": model,
        "messages": request_messages,
        "stream": True,
        "extra_body": {"thinking": {"type": "enabled" if thinking_on else "disabled"}},
    }
    if thinking_on:
        kwargs["reasoning_effort"] = "high"

    reasoning = ""
    content = ""
    try:
        stream = client.chat.completions.create(**kwargs)
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            reasoning += delta_field(delta, "reasoning_content")
            content += delta_field(delta, "content")
            shown = shown[:-1] + [
                {"role": "assistant", "content": bubble(reasoning, content)}
            ]
            yield shown, api_messages
    except APIError as exc:
        shown = shown[:-1] + [{"role": "assistant", "content": error_text(exc)}]
        yield shown, api_messages
        return

    final_messages = request_messages + [
        {
            "role": "assistant",
            "content": content,
            "reasoning_content": reasoning,
        }
    ]
    yield shown, final_messages


def clear_chat():
    return [], []


def capture_input(message):
    return message, {"text": "", "files": []}


with gr.Blocks(title="DeepSeek 多轮对话") as demo:
    gr.Markdown("每次请求都会重发完整对话。看图请选择 deepseek-flash。")
    with gr.Row():
        model = gr.Dropdown(
            choices=[
                ("deepseek-flash（支持看图）", "deepseek-flash"),
                ("deepseek-v4-pro（仅文字）", "deepseek-v4-pro"),
            ],
            value="deepseek-flash",
            label="模型",
        )
        thinking = gr.Radio(
            choices=[("打开", "enabled"), ("关闭", "disabled")],
            value="enabled",
            label="思考模式",
        )
    chatbot = gr.Chatbot(height=560, label="对话")
    box = gr.MultimodalTextbox(
        file_types=["image"],
        file_count="multiple",
        sources=["upload"],
        placeholder="输入文字，可附带一张或多张图片",
        max_plain_text_length=8000,
        submit_btn=True,
        show_label=False,
    )
    clear_btn = gr.Button("清空对话")
    api_messages = gr.State([])
    pending = gr.State({"text": "", "files": []})

    box.submit(
        capture_input,
        inputs=box,
        outputs=[pending, box],
    ).then(
        respond,
        inputs=[pending, chatbot, api_messages, model, thinking],
        outputs=[chatbot, api_messages],
    )
    clear_btn.click(clear_chat, outputs=[chatbot, api_messages])
    # 对话区右上角的清空只改气泡，这里同时清掉要重发的 messages。
    chatbot.clear(lambda: [], outputs=api_messages)


if __name__ == "__main__":
    demo.launch(server_port=7861)
