"""请求/响应数据模型。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    provider: str = "deepseek"
    base_url: str = ""
    model: str = ""
    api_key: str = ""
    api_style: Literal["openai", "anthropic", "gemini"] = "openai"
    messages: list[dict[str, Any]] = Field(default_factory=list)
    thinking: bool = True
    # 用户可在设置面板覆盖预设的思考参数；为空时使用预设值
    thinking_params: dict[str, Any] | None = None

    @field_validator("messages")
    @classmethod
    def check_messages(cls, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not value:
            raise ValueError("messages 不能为空")
        if len(value) > 200:
            raise ValueError("对话轮次过多，请新建对话")
        for item in value:
            if not isinstance(item, dict) or item.get("role") not in ("system", "user", "assistant"):
                raise ValueError("消息格式不正确：role 必须是 system/user/assistant")
            if not isinstance(item.get("content"), (str, list)):
                raise ValueError("消息格式不正确：content 必须是字符串或内容块数组")
        return value


class TestConnectionRequest(BaseModel):
    provider: str = "deepseek"
    base_url: str = ""
    model: str = ""
    api_key: str = ""
    api_style: Literal["openai", "anthropic", "gemini"] = "openai"


class HealthResponse(BaseModel):
    status: str
    version: str
