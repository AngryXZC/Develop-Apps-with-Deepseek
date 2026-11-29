# 多模态流式问答 Web

一个本地可运行的 Web 问答应用：支持文字、图片 URL、本地图片输入，流式返回大模型的**思考过程（thinking）**与**最终答案（answer）**，并以不同背景色和字号区分。默认使用 DeepSeek 的 OpenAI 兼容接口与 `deepseek-flash` 模型，默认开启思考模式。

## 技术栈

**后端**
- Python 3.10+ / FastAPI / Uvicorn
- httpx（异步流式请求）
- Pydantic v2（请求校验）
- 直接解析 SSE，不依赖特定厂商 SDK

**前端**
- 原生 HTML + CSS + JavaScript（无构建步骤）
- marked（Markdown）、KaTeX（LaTeX）、highlight.js（代码高亮）、DOMPurify（HTML 净化）
- 所有前端依赖已放在 `static/vendor/`，**离线可用**
- 使用 `fetch` + `ReadableStream` 消费 SSE 流

## 快速开始

```bash
cd 项目目录
python3 -m pip install -r requirements.txt
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

浏览器打开 <http://127.0.0.1:8000>。

也可直接运行脚本：`./start.sh`（macOS/Linux）或 `start.bat`（Windows）。

### .env 配置

项目根目录 `.env` 只需一行 API Key（当前文件已是这种格式）：

```
sk-xxxxxxxxxxxxxxxx
```

也支持标准键值对，并可用环境变量覆盖：

```
DEEPSEEK_API_KEY=sk-xxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
```

> 前端首次加载时通过 `GET /api/config` 读取该 Key；之后修改的设置保存在浏览器 localStorage 中。本项目面向本机使用，请勿部署到公网而不加访问控制。

## 已实现功能

| 需求 | 实现 |
| --- | --- |
| 文本 / 图像 / 多轮问答 | `messages` 按 OpenAI 规范拼接；图片支持 `data:` base64 与 `http(s)` URL；assistant 历史轮次自动回传 |
| 流式输出 | `POST /api/chat` 返回 SSE 事件：`delta`（结构与内容增量）、`done`（usage）、`error`；长思考期间自动发送心跳 |
| 思考模式 | 默认开启。DeepSeek 使用 `thinking: {"type":"enabled"}` + `reasoning_effort: "high"`；响应中的 `reasoning_content` 单独呈现 |
| 模型设置 | 17 个预设：DeepSeek / Kimi / GLM / Qwen / Minimax / Step / Mimo / Longcat / doubao / ERNIE / Claude / GPT / Gemini / Grok / MuseSpark / Minstral / 自定义；每个预设带默认 URL 与 ModelName；DeepSeek 默认 `https://api.deepseek.com` + `deepseek-flash` |
| 测试连接 | 设置面板“测试连接”按钮调用 `POST /api/test`，返回成功/失败原因与耗时 |
| 图片操作 | 打开本地图片（拖拽亦可）、输入图片 URL、缩略图预览、点击放大、删除；大图自动压缩到 1600px 以控制请求体大小 |
| 思考 / 答案区分 | 思考区为浅紫背景、12.5px 字号、可折叠；答案区为白/深色卡片、14px 字号 |
| Markdown + LaTeX | 行内/块级公式、`$...$` / `$$...$$` / `\(...\)` / `\[...\]`；代码高亮；表格、列表、引用等 |
| 历史对话 | 左侧列表，新建 / 点击切换 / 搜索 / 删除；导出当前对话、导出全部对话、从 JSON 加载；自动保存到 localStorage |
| 颜色主题 | 天空蓝（默认）、深海青、森林绿、暖阳橙、樱花粉、暮光紫、午夜黑、石墨灰 |

### 接口协议适配

除 OpenAI Chat Completions 外，后端还内置了两种适配，可在设置面板的“接口协议”中选择：

- `anthropic`：Anthropic Messages，支持 `thinking_delta` / `text_delta` 流式事件
- `gemini`：Gemini `streamGenerateContent?alt=sse`，支持带 `thought: true` 的推理分片

思考参数可通过“思考模式附加参数（JSON，高级）”覆盖预设值；填 `{}` 表示不发送思考参数。

### 历史对话 JSON 格式

```json
{
  "format": "multimodal-chat-history",
  "version": 1,
  "exportedAt": "2026-11-26T03:00:00.000Z",
  "conversations": [
    {
      "id": "c_xxx",
      "title": "对话标题",
      "createdAt": "2026-11-26T03:00:00.000Z",
      "updatedAt": "2026-11-26T03:00:00.000Z",
      "messages": [
        {
          "id": "m_xxx",
          "role": "user",
          "content": [
            {"type": "text", "text": "这张图里有什么？"},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}
          ],
          "createdAt": "..."
        },
        {
          "id": "m_yyy",
          "role": "assistant",
          "thinking": "...",
          "content": "Markdown 答案",
          "createdAt": "..."
        }
      ]
    }
  ]
}
```

导入时也接受裸数组或单个对话对象。含图片的对话会保留图片 URL/base64，因此导出的 JSON 可能较大。

## 目录结构

```
.
├── app/
│   ├── main.py          # FastAPI 路由与 SSE 响应
│   ├── llm.py           # 三种协议适配、请求构造、SSE 解析
│   ├── models.py        # 请求模型校验
│   ├── presets.py       # 17 个模型预设
│   └── config.py        # .env 解析
├── static/
│   ├── index.html       # 页面结构
│   ├── css/             # 布局样式、8 套主题变量
│   ├── js/              # 主逻辑、历史管理、Markdown/LaTeX 渲染
│   └── vendor/          # 本地化的前端依赖（含 KaTeX 字体）
├── tests/
│   ├── test_unit.py     # 无网络单元测试
│   └── test_live.py     # 真实 API Key 端到端测试
├── .env                 # DeepSeek API Key
├── requirements.txt
└── README.md
```

## 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 前端页面 |
| GET | `/api/config` | 预设列表与 `.env` 默认值 |
| GET | `/api/health` | 健康检查 |
| POST | `/api/test` | 测试 API Key / 模型是否可用 |
| POST | `/api/chat` | SSE 流式问答 |
| GET | `/api/docs` | FastAPI 自动生成的接口文档 |

## 测试

```bash
# 单元测试（无需网络）
python3 -m pytest

# 真实 DeepSeek 接口端到端测试（会消耗少量 token）
RUN_LIVE_TESTS=1 python3 -m pytest tests/test_live.py -v
```

端到端测试覆盖：连接测试（正确/错误 Key）、思考模式文本流、多轮上下文、base64 图片问答、外部图片 URL 问答。此外还在 Chrome 中验证了设置面板、主题切换、流式渲染、LaTeX/代码高亮、图片预览、历史导出等交互。

## 参考文档

- [DeepSeek 思考模式](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode/)
- [DeepSeek 多轮对话](https://api-docs.deepseek.com/zh-cn/guides/multi_round_chat/)
- [DeepSeek 图像理解](https://api-docs.deepseek.com/zh-cn/guides/vision/)
