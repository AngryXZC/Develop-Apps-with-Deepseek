""".env 配置读取与默认值管理。

项目根目录的 .env 既支持标准的 KEY=VALUE 形式，也支持只写一行裸 API Key
（例如 ``sk-xxxxxxxx``，本项目的初始文件即这种形式）。
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"


def parse_env_file(path: Path | str = ENV_PATH) -> dict[str, str]:
    """解析 .env 文件为字典；裸 Key 行映射为 DEEPSEEK_API_KEY。"""
    result: dict[str, str] = {}
    file_path = Path(path)
    if not file_path.exists():
        return result

    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            if key:
                result[key] = value
        else:
            # 裸 API Key（本项目 .env 的初始格式）
            result.setdefault("DEEPSEEK_API_KEY", line.strip().strip("'\""))
    return result


def load_defaults(path: Path | str = ENV_PATH) -> dict[str, str]:
    """返回前端初始化所需的默认配置（API Key / URL / 模型名）。"""
    env = parse_env_file(path)
    return {
        "api_key": (
            os.getenv("DEEPSEEK_API_KEY")
            or env.get("DEEPSEEK_API_KEY")
            or env.get("OPENAI_API_KEY")
            or ""
        ),
        "base_url": os.getenv("DEEPSEEK_BASE_URL") or env.get("DEEPSEEK_BASE_URL") or DEFAULT_BASE_URL,
        "model": os.getenv("DEEPSEEK_MODEL") or env.get("DEEPSEEK_MODEL") or DEFAULT_MODEL,
        "provider": "deepseek",
    }
