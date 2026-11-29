"""内置大模型预设。

每个预设包含：
- id/name：唯一标识与展示名称
- base_url / model：默认的接口地址与模型名（均可在前端修改）
- api_style：请求协议风格，openai / anthropic / gemini
- thinking_params：开启思考模式时附加到请求体中的参数
- vision：是否支持图片输入
- note：设置面板中的提示文字
"""

from __future__ import annotations

PRESETS: list[dict] = [
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-flash",
        "api_style": "openai",
        "thinking_params": {"thinking": {"type": "enabled"}, "reasoning_effort": "high"},
        "vision": True,
        "note": "默认模型 deepseek-flash；思考内容由 reasoning_content 字段流式返回。",
    },
    {
        "id": "kimi",
        "name": "Kimi",
        "base_url": "https://api.moonshot.cn/v1",
        "model": "kimi-k2-thinking",
        "api_style": "openai",
        "thinking_params": {"thinking": {"type": "enabled"}},
        "vision": True,
        "note": "月之暗面 Moonshot OpenAI 兼容接口。",
    },
    {
        "id": "glm",
        "name": "GLM",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4.6",
        "api_style": "openai",
        "thinking_params": {"thinking": {"type": "enabled"}},
        "vision": True,
        "note": "智谱 BigModel OpenAI 兼容接口。",
    },
    {
        "id": "qwen",
        "name": "Qwen",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen3-vl-plus",
        "api_style": "openai",
        "thinking_params": {"enable_thinking": True},
        "vision": True,
        "note": "阿里云百炼 DashScope OpenAI 兼容模式。",
    },
    {
        "id": "minimax",
        "name": "Minimax",
        "base_url": "https://api.minimaxi.com/v1",
        "model": "MiniMax-M2",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "MiniMax OpenAI 兼容接口。",
    },
    {
        "id": "step",
        "name": "Step",
        "base_url": "https://api.stepfun.com/v1",
        "model": "step-3.5-flash",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "阶跃星辰 StepFun OpenAI 兼容接口。",
    },
    {
        "id": "mimo",
        "name": "Mimo",
        "base_url": "https://api.xiaomimimo.com/v1",
        "model": "mimo-v2-flash",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "小米 MiMo OpenAI 兼容接口。",
    },
    {
        "id": "longcat",
        "name": "Longcat",
        "base_url": "https://api.longcat.chat/openai/v1",
        "model": "LongCat-Flash-Chat",
        "api_style": "openai",
        "thinking_params": {},
        "vision": False,
        "note": "美团 LongCat OpenAI 兼容接口。",
    },
    {
        "id": "doubao",
        "name": "doubao",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "model": "doubao-seed-1-6-vision-250815",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "火山引擎方舟 OpenAI 兼容接口；ModelName 通常可填模型 ID 或接入点 ID。",
    },
    {
        "id": "ernie",
        "name": "ERNIE",
        "base_url": "https://qianfan.baidubce.com/v2",
        "model": "ernie-4.5-vl-28b-a3b",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "百度千帆 OpenAI 兼容接口。",
    },
    {
        "id": "claude",
        "name": "Claude",
        "base_url": "https://api.anthropic.com/v1",
        "model": "claude-sonnet-4-5",
        "api_style": "anthropic",
        "thinking_params": {"budget_tokens": 2048},
        "vision": True,
        "note": "Anthropic Messages 协议；如需兼容端点可自行修改 URL。",
    },
    {
        "id": "gpt",
        "name": "GPT",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "OpenAI Chat Completions 协议。",
    },
    {
        "id": "gemini",
        "name": "Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "model": "gemini-2.5-flash",
        "api_style": "gemini",
        "thinking_params": {"thinkingBudget": 2048},
        "vision": True,
        "note": "Google Gemini generateContent (SSE) 协议。",
    },
    {
        "id": "grok",
        "name": "Grok",
        "base_url": "https://api.x.ai/v1",
        "model": "grok-4",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "xAI OpenAI 兼容接口。",
    },
    {
        "id": "musespark",
        "name": "MuseSpark",
        "base_url": "https://spark-api-open.xf-yun.com/v1",
        "model": "spark-4.0-ultra",
        "api_style": "openai",
        "thinking_params": {},
        "vision": False,
        "note": "讯飞星火 OpenAI 兼容接口。",
    },
    {
        "id": "minstral",
        "name": "Minstral",
        "base_url": "https://api.mistral.ai/v1",
        "model": "mistral-large-latest",
        "api_style": "openai",
        "thinking_params": {},
        "vision": False,
        "note": "Mistral AI OpenAI 兼容接口。",
    },
    {
        "id": "custom",
        "name": "自定义",
        "base_url": "",
        "model": "",
        "api_style": "openai",
        "thinking_params": {},
        "vision": True,
        "note": "填写任意 OpenAI 兼容（或 Anthropic / Gemini）服务地址。",
    },
]

PRESET_MAP: dict[str, dict] = {p["id"]: p for p in PRESETS}


def get_preset(provider_id: str) -> dict:
    """返回预设的副本，避免调用方修改全局配置。"""
    preset = PRESET_MAP.get(provider_id)
    return dict(preset) if preset else dict(PRESET_MAP["custom"])
