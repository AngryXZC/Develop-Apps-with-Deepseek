# 大模型流式问答 Web

一个基于 Web 的多模态大模型问答应用：支持文字 + 图片输入、SSE 流式输出、思考过程展示、Markdown / LaTeX 渲染、多厂商切换、历史对话管理与多套主题。

默认使用 **DeepSeek（deepseek-flash）**，并默认开启思考模式。

---

## 功能特性

- **多模态输入**：文字 + 图片（本地文件 / 图片 URL），支持预览、删除，最多 4 张
- **流式输出**：服务端 SSE 逐字推送，前端增量渲染
- **思考过程**：thinking 与 answer 分区展示（不同底色、不同字号），可折叠
- **Markdown + LaTeX**：markdown-it 渲染，KaTeX 处理 $...$ 、$$...$$ 、\(...\) 、\[...\]
- **代码高亮**：highlight.js（github-dark 主题）
- **多厂商配置**：17 个预设（DeepSeek / Kimi / GLM / Qwen / Minimax / Step / Mimo / Longcat / doubao / ERNIE / Claude / GPT / Gemini / Grok / MuseSpark / Minstral / 自定义），每个可改 Base URL、Model、API Key
- **测试连接**：优先探测 GET /models，不可用时回退到一次极小的对话请求
- **历史对话**：左侧列表、点击切换、删除；导出当前 / 导出全部 / 导入 JSON
- **6 套主题**：天空蓝（默认）、暗夜、薄荷绿、紫罗兰、落日橙、石墨灰
- **多轮对话**：完整上下文回传，思考内容不进入下一轮上下文（符合 DeepSeek 规范）
- **响应式**：窄屏侧栏自动收起为抽屉

---

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | Python 3.10+ / FastAPI / Uvicorn |
| 上游调用 | httpx（异步流式转发） |
| 传输 | SSE（text/event-stream） |
| 前端 | 原生 HTML / CSS / JavaScript（无构建步骤） |
| Markdown | markdown-it 14 |
| 公式 | KaTeX 0.16（含 auto-render） |
| 代码高亮 | highlight.js 11 |
| 存储 | 浏览器 localStorage（对话与配置） |

前端依赖全部**本地化**放在 web/vendor/，不依赖 CDN，离线可用。

---

## 目录结构

    .
    ├── main.py                 # FastAPI 后端：/api/chat、/api/test、/api/providers
    ├── requirements.txt
    ├── run.sh                  # 一键启动（自动建 venv、装依赖）
    ├── .env                    # DeepSeek API Key（不要提交到公开仓库）
    ├── README.md
    └── web/
        ├── index.html
        ├── styles.css          # 主题变量 + 布局 + 组件样式
        ├── app.js              # 会话管理、流式解析、渲染、设置、导入导出
        └── vendor/
            ├── markdown-it/
            ├── katex/          # 含 fonts/ 与 contrib/auto-render
            └── highlight/

---

## 快速开始

### 1. 准备 API Key

.env 支持两种写法，二选一：

    DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx

或者文件里只放一行裸 Key：

    sk-xxxxxxxxxxxxxxxx

后端会读取 DEEPSEEK_API_KEY / DEEPSEEK_KEY / OPENAI_API_KEY，也兼容「裸 Key」写法。
.env 不要提交到公开仓库。

### 2. 安装依赖

    cd 大模型流式问答Web
    python3 -m venv .venv
    ./.venv/bin/pip install -r requirements.txt

### 3. 启动

    ./run.sh

或者手动：

    ./.venv/bin/python main.py
    # 自定义端口
    PORT=9000 ./.venv/bin/python main.py

默认地址：**http://127.0.0.1:8770**

端口被占用时用 PORT=xxxx 换一个。

### 4. 打开页面

浏览器访问 http://127.0.0.1:8770 ，直接在输入框提问即可。

---

## 使用说明

### 提问

- Enter 发送，Shift + Enter 换行
- 生成过程中按钮变为「停止」，点击可中断（后端连接随之断开）
- 支持粘贴剪贴板图片（Ctrl/Cmd + V）

### 图片

三种方式：

1. 点击输入框左侧 🖼 选择本地图片（可多选）
2. 点击 🔗 输入图片 URL
3. 直接粘贴截图

本地图片会在浏览器端**等比压缩**（最长边 1280px，JPEG q=0.86）后转 base64 发送，避免请求体过大。

### 设置

右上角 ⚙ 设置：

- 选择厂商 → 自动填充该厂商的默认 Base URL 与 Model（可修改）
- 填写 API Key（DeepSeek 可留空，自动使用 .env）
- 「测试连接」验证 Key 与地址
- 开关思考模式

每个厂商的配置独立保存在浏览器本地，切换回来不会丢。

### 历史对话

- 左侧列表：点击切换，× 删除
- **保存当前**：导出当前对话为 chat-<id>.json
- **保存所有**：导出 { app, version, exportedAt, conversations: [...] }
- **加载历史**：导入上述任一格式的 JSON

### 主题

右上角下拉切换，选择会记住。默认「天空蓝」。

---

## 历史对话 JSON 格式

单个对话：

    {
      "id": "c_xxx",
      "title": "对话标题",
      "createdAt": 1795660000000,
      "updatedAt": 1795660100000,
      "messages": [
        {
          "role": "user",
          "content": "这张图里是什么？",
          "images": ["data:image/jpeg;base64,..."],
          "ts": 1795660000000
        },
        {
          "role": "assistant",
          "content": "是一只猫。",
          "reasoning": "用户问图片内容……",
          "ts": 1795660010000
        }
      ]
    }

全部对话：

    {
      "app": "llm-stream-web",
      "version": 1,
      "exportedAt": "2026-11-26T03:30:00.000Z",
      "conversations": [ ... ]
    }

---

## 接口说明

### GET /api/providers

返回厂商预设（不含 Key），hasEnvKey 表示后端是否读到内置 Key。

### POST /api/chat

请求：

    {
      "messages": [
        { "role": "user", "content": "你好" }
      ],
      "config": {
        "providerId": "deepseek",
        "baseUrl": "https://api.deepseek.com",
        "model": "deepseek-flash",
        "apiKey": "",
        "thinking": true,
        "effort": "high"
      }
    }

多模态消息的 content 为块数组：

    [
      { "type": "text", "text": "这张图里是什么？" },
      { "type": "image_url", "image_url": { "url": "data:image/jpeg;base64,..." } }
    ]

响应为 SSE，每行 data: {...}

| type | 含义 |
|------|------|
| reasoning | 思维链增量 |
| content | 正文增量 |
| finish | 上游 finish_reason |
| usage | token 用量（上游返回时才有） |
| elapsed | 总耗时（毫秒） |
| error | 错误信息 |
| done | 结束 |

### POST /api/test

    { "providerId": "deepseek", "baseUrl": "...", "model": "...", "apiKey": "" }

返回 { ok, message, mode, latency }。

---

## 厂商默认值

| 厂商 | 默认 Base URL | 默认 Model |
|------|--------------|-----------|
| DeepSeek | https://api.deepseek.com | deepseek-flash |
| Kimi | https://api.moonshot.cn/v1 | kimi-latest |
| GLM | https://open.bigmodel.cn/api/paas/v4 | glm-4.6 |
| Qwen | https://dashscope.aliyuncs.com/compatible-mode/v1 | qwen-plus |
| Minimax | https://api.minimax.chat/v1 | MiniMax-Text-01 |
| Step | https://api.stepfun.com/v1 | step-2-16k |
| Mimo | https://api.xiaomimimo.com/v1 | mimo-v2-flash |
| Longcat | https://api.longcat.chat/openai/v1 | LongCat-Flash-Chat |
| doubao | https://ark.cn-beijing.volces.com/api/v3 | doubao-seed-1-6-250615 |
| ERNIE | https://qianfan.baidubce.com/v2 | ernie-4.5-turbo-128k |
| Claude | https://api.anthropic.com/v1 | claude-sonnet-4-5 |
| GPT | https://api.openai.com/v1 | gpt-5.1 |
| Gemini | https://generativelanguage.googleapis.com/v1beta/openai | gemini-2.5-pro |
| Grok | https://api.x.ai/v1 | grok-4 |
| MuseSpark | https://api.musespark.ai/v1 | musespark-chat |
| Minstral | https://api.mistral.ai/v1 | mistral-large-latest |
| 自定义 | 空 | 空 |

说明：

- 除 DeepSeek 外，其余默认值仅作**起始模板**。各厂商模型名更新较快，请在「设置」里改成你账号实际可用的模型。
- **Claude** 原生接口不是 OpenAI 兼容协议；如需使用，请填写兼容网关地址（如 one-api / new-api）或支持 OpenAI 兼容的代理地址。
- 思考参数按厂商适配：DeepSeek / GLM 用 thinking.type，Qwen 用 enable_thinking，其余不注入（由厂商默认行为决定）。
- doubao 通常需要填写「推理接入点 ID」而非模型名，请按你的火山方舟配置填写。

---

## 常见问题

**Q：页面打开空白 / 静态资源 404？**
确认从 http://127.0.0.1:8770 访问，而不是直接双击 index.html（后者无法加载 /static）。

**Q：提示「缺少 API Key」？**
DeepSeek 会优先用 .env；其它厂商需在设置里填。若 .env 改了 Key，需要重启后端。

**Q：图片报「Failed to download image」？**
说明用的是图片 URL，但上游服务下载不到（网络、防盗链、超时）。改用本地上传（base64）即可。

**Q：上游返回 400 / 401？**
设置里点「测试连接」看具体报错。401 多为 Key 错误；400 多为模型名不存在或参数不被支持。

**Q：端口被占用？**
PORT=9000 ./run.sh。

**Q：终端/浏览器走了系统代理，访问 127.0.0.1 失败？**
把 127.0.0.1 与 localhost 加入 NO_PROXY，或临时关闭代理。

**Q：历史对话存在哪？**
浏览器 localStorage（oc_chat_convs_v1）。换浏览器/清缓存会丢，重要对话请用「保存所有」导出 JSON。

---

## 已知限制

- 对话与 Key 存在浏览器本地，**没有账号体系，也没有服务端数据库**
- 单次最多 4 张图片；超大图会在前端压缩
- 历史对话受 localStorage 容量限制（约 5–10MB），图片多的对话占用较大
- 生成过程中切换会话不会中断当前请求（请求仍绑定原会话的 DOM 引用，渲染照常完成）
- 未做鉴权：服务默认只监听 127.0.0.1，请勿直接暴露到公网

---

## 测试记录

已用真实 DeepSeek Key 验证：

| 场景 | 结果 |
|------|------|
| GET / 与全部静态资源 | 200 |
| GET /api/providers | 17 个厂商 |
| POST /api/test（DeepSeek） | 成功，返回可用模型列表 |
| 流式文本问答 | 正常，reasoning 与 content 分别推送 |
| 多轮对话（上下文记忆） | 正确（我姓王 → 王） |
| 关闭思考模式 | 生效（不再返回 reasoning，仅正文） |
| 错误 Key | 上游 401，前端显示明确错误 |
| 本地图片 base64 视觉问答 | 正确识别截图内容 |
| 图片 URL | 依赖上游可下载性，部分公网图会被拒 |
