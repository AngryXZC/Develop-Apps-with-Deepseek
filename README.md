# ai_code_project

《大模型应用开发极简入门》的学习笔记与代码整理。

按书中章节练习 OpenAI 兼容 API（当前用 DeepSeek），边读边写、边跑边记。第二、三、四章示例已可运行。

`ai应用工程师培训/` 是 AI 应用工程师培训期间的练习目录，和书中章节示例分开。

每日小结写在 Notion，父页面「大模型应用极简入门」：[第二章深入了解 OpenAI API](https://app.notion.com/p/3e42386ee733810ab729f2477c342af2)、[第三章 构建应用](https://app.notion.com/p/42c2386ee73381d8afadca88b5330cab)、[第四章 OpenAI 高级 LLM 集成策略](https://app.notion.com/p/42c2386ee7338161b947e91cf395ad2d)。仓库里不再放 `笔记/`。

## 环境

- Conda 环境：`ai_code`
- Python：3.11（环境内）
- 依赖：`openai`（OpenAI Python SDK，兼容 DeepSeek）

解释器路径（Cursor 已配置）：

`/opt/homebrew/Caskroom/miniconda/base/envs/ai_code/bin/python`

```bash
conda activate ai_code
# 在项目根目录运行第二章示例
python 第二章/api_invoke.py
python 第二章/vision_invoke.py
python 第二章/vision_local_invoke.py
python 第二章/vision_multi_invoke.py
python 第二章/json_invoke.py
python 第二章/tools_invoke.py
python 第二章/embedding_local.py
python 第二章/tts_invoke.py
python 第二章/stt_invoke.py
python 第二章/speech_translate_invoke.py
python 第三章/journalist_invoke.py
python 第三章/transcript_summary_invoke.py
python 第三章/document_summary_invoke.py
python 第三章/sentiment_invoke.py
python 第三章/async_invoke.py
python 第三章/video_summary_invoke.py
python 第三章/data_service.py
python 第三章/intent_service.py
python 第三章/response_service.py
python 第三章/run.py
python 第三章/whisper_transcribe.py
python 第三章/state_machine.py
python 第三章/assistant_ui.py
python 第四章/chat_completion.py
python 第四章/promptor.py
python 第四章/finetune/run_finetune.py --submit
python 第四章/finetune/call_model.py
python 第四章/finetune/plot_loss.py
python 第五章/dynamic_prompt.py
python 第五章/agent_tools.py
python 第五章/simulated_search.py
python 第五章/conversation.py
python 第五章/rag_pdf.py
python 第五章/llama_index_rag.py
python 第五章/llama_index_weaviate.py
```

不要用 Homebrew 的 `pip3` 往系统 Python 装包。应在已激活的 `ai_code` 里：

```bash
python -m pip install openai dashscope tiktoken sentence-transformers funasr kaldi-native-fbank edge-tts faster-whisper opencv-python pypdf redis gradio matplotlib langchain-openai langchain llama-index llama-index-embeddings-huggingface llama-index-readers-file weaviate-client llama-index-vector-stores-weaviate
```

### 目录结构

```text
ai_code_project/
├── README.md
├── ai应用工程师培训/     # AI 应用工程师培训期间的练习
├── 图片/                 # 本地视觉示例用图（项目根）
│   ├── 百度图片_龙.png
│   └── 百度图片_青龙.png
├── 第二章/               # 第 2 章代码
    ├── api_invoke.py
    ├── vision_invoke.py
    ├── vision_local_invoke.py
    ├── vision_multi_invoke.py
    ├── json_invoke.py
    ├── tools_invoke.py
    ├── embedding_local.py
    ├── tts_invoke.py
    ├── stt_invoke.py
    └── speech_translate_invoke.py
├── 第三章/               # 第 3 章代码
    ├── journalist_invoke.py
    ├── transcript.txt
    ├── transcript_summary_invoke.py
    ├── files/
    │   └── document1.txt
    ├── document_summary_invoke.py
    ├── sentiment_invoke.py
    ├── sentiment_roc.png
    ├── async_invoke.py
    ├── video_summary_invoke.py
    ├── data_service.py
    ├── intent_service.py
    ├── response_service.py
    ├── run.py
    ├── whisper_transcribe.py
    ├── state_machine.py
    ├── assistant_ui.py
    ├── pdf/
    │   ├── ExplorersGuide.pdf          # run.py 默认用这本
    │   └── 系统架构设计师第二版.pdf
    └── 视频/
        ├── sample_640x360.mp4
        └── test.mp4
└── 第四章/               # 第 4 章代码
    ├── chat_completion.py
    ├── promptor.py
    └── finetune/
        ├── train.jsonl       # 千问 SFT 训练集，29 条
        ├── valid.jsonl       # 验证集，9 条
        ├── run_finetune.py   # 上传 JSONL 并提交 qwen3-8b LoRA
        ├── call_model.py     # 调用已部署的微调模型
        └── plot_loss.py      # 从任务日志画训练损失和验证损失
└── 第五章/               # 停在 5.3，下次从这一节的下一小节继续
    ├── 与书的差异.md       # 开篇到 5.3：书上的框架、包、智能体、记忆、嵌入、LlamaIndex、插件和现在的差异
    ├── langchain-1.7-模块.svg  # 对照图 5-1：1.7 主包和 classic
    ├── dynamic_prompt.py   # 5.1.2：模板填空后调用 deepseek-flash
    ├── agent_tools.py      # 5.1.3：查维基百科再开平方，deepseek-flash
    ├── simulated_search.py # 虚构比赛：不给工具就不知道，搜索后开平方
    ├── conversation.py     # 5.1.4：两轮对话自己重发 messages
    ├── rag_pdf.py          # 5.1.5：bge-m3 检索指南 PDF，再交给 deepseek-flash
    ├── llama_index_rag.py  # 5.2.1：LlamaIndex 检索同一本 PDF，deepseek-flash 回答
    └── llama_index_weaviate.py  # 5.2.3：同一本 PDF 写入本机 Weaviate 再提问
```

本地图片路径由脚本用「项目根 / 图片 / …」解析（`Path(__file__).parent.parent / "图片"`），因此请在**项目根**执行 `python 第二章/...`，或从任意 cwd 运行均可（不依赖当前工作目录）。

### API Key

密钥放环境变量，不要写进代码、不要提交 git。当前代码读的是：

```bash
export DEEPSEEK_API_CODE_KEY='你的密钥'
export DASHSCOPE_API_KEY='你的百炼密钥'
```

macOS（zsh）长期生效：把上面这行加到 `~/.zshrc`，然后 `source ~/.zshrc`。

Cursor 用 ▶ 运行时，若读不到变量：在集成终端里先 `source ~/.zshrc`，或重启 Cursor。

DeepSeek 密钥在 [DeepSeek 开放平台](https://platform.deepseek.com/api_keys) 创建。百炼密钥在阿里云百炼控制台创建，给 `第四章/finetune/` 里的脚本用。

## 第三章小结

第三章是把对话接口用进几个小应用。模型默认 `deepseek-flash`；情感分析另用 `deepseek-v4-pro` 做对照。密钥仍是环境变量 `DEEPSEEK_API_CODE_KEY`。

| 一块 | 脚本 | 实际跑法 |
|------|------|----------|
| 把任务写具体 | `journalist_invoke.py`、`transcript_summary_invoke.py`、`document_summary_invoke.py` | 记者助手用角色和 FACTS / TONE / LENGTH / STYLE；转写和文档都整段放进一条 user 消息。文档摘要要求 JSON |
| 看视频 | `video_summary_invoke.py` | OpenCV 每 50 帧抽一张，连同中文提示词发给视觉模型 |
| 按 PDF 回答 | `data_service.py`、`intent_service.py`、`response_service.py`、`run.py` | 本机 `BAAI/bge-m3` 做 1024 维嵌入，写入 Docker 里的 Redis，再按关键词检索。回答只能根据检索到的原文。默认 PDF 是书中的 `ExplorersGuide.pdf`，问题是 “Where to find treasure chests?”。每次运行都会删索引并重新嵌入，这是为了单文件能跑通；文档不变时，入库做一次即可。同目录还有《系统架构设计师第二版》，不是默认输入 |
| 个人助理 | `whisper_transcribe.py`、`state_machine.py`、`assistant_ui.py` | faster-whisper `base` 转写。状态机从 START 分类，可回答、追问或打印写邮件动作，不接 Gmail。停在 MORE 时，下一句接在同一段历史上。Gradio 用麦克风录音后走这条链路 |
| 情感与异步 | `sentiment_invoke.py`、`async_invoke.py` | `logprobs` 把第一个 token 上 positive / negative 的对数概率还原成概率，各 10 条正负评论画 ROC（书中是各 100 条）。20 条上 flash 的 AUC 和准确率都是 1.0000，v4-pro 都是 0.9500，图在 `sentiment_roc.png`。异步示例用 `asyncio.gather` 同时流式写故事和倒数 |

需要第一个 token 就是正文或标签时（情感分类、流式故事），请求里关掉思考，否则先出来的是推理文字。聊天接口仍无状态，多轮由代码自己保存并重发 `messages`。

## 第四章小结

第四章是 OpenAI 高级 LLM 集成策略。目前做到 4.1 提示工程和 4.2 微调。4.1 的模型仍是 `deepseek-flash`，密钥是 `DEEPSEEK_API_CODE_KEY`。4.2 用百炼千问，密钥是 `DASHSCOPE_API_KEY`。`chat_completion` 把一整段提示词放进一条 user 消息，关掉思考后返回正文。书上默认温度是 0；`deepseek-flash` 在非思考模式下会忽略传入的 temperature。

| 一块 | 脚本 | 实际跑法 |
|------|------|----------|
| 单轮封装 | `chat_completion.py` | 一段提示词进，模型文字出。笛卡尔那句补成 “I think, therefore I am”，措辞和书里的 GPT-4 不同 |
| 角色、上下文、任务 | 同一文件里注释保留的午餐示例 | 写上素食、每天运动两小时、不吃绿叶菜后，给出鹰嘴豆红薯咖喱和做法。让模型先提问、不要直接做任务时，它列出了运动强度、蛋白质、过敏等十个问题。加上食材克数表、不要做法后，返回咖喱配藜麦的克数表。再加上营养师角色后，返回豆腐鹰嘴豆能量碗和克数表 |
| 零样本思维链 | 同一文件 | `369 * 1235` 直接问，拆成 1000、200、30、5，得 455715。加上 “Let's think step by step” 后改成 1200 加 35，结果仍是 455715。书中论文是 [Large Language Models are Zero-Shot Reasoners](https://arxiv.org/abs/2205.11916)。少样本那篇是 [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165) |
| JSON 输出 | 同一文件，当前入口 | 要 5 个动物名，输出须能被 `json.loads` 接受，并传 `response_format=json_object`。模型名用默认 `deepseek-flash`。写成 `gpt-4-1106-preview` 时 DeepSeek 返回 400 |
| 迭代改提示词 | `promptor.py` | 审查者打分，提问者用 JSON 问最多 4 个问题，提示词生成者重写。提示词里仍把 Promptor 和 GPT 写成两个实体。一次回答清真、番茄、亚洲菜、工作日快手，推荐番茄炒蛋。一次回答素食、番茄、10 分钟、只给自己做，推荐番茄白芸豆快炒。一次用中文要求 10 块以内且能吃饱，生成的提示词把预算写成 30 元，表格给出黄焖鸡、兰州牛肉面和盒饭 |

书中的提示词合集 awesome-chatgpt-prompts 现已改名为 [prompts.chat](https://github.com/f/prompts.chat)。译者注里的 [promptfoo](https://www.promptfoo.dev/docs/intro/) 用来并排测试提示词，[DSPy](https://dspy.ai/) 用声明式模块写程序再按指标改提示词。这两处没有本地脚本。

## 当前进度

| 文件 | 内容 |
|------|------|
| `第二章/api_invoke.py` | `chat.completions.create`：单轮/多轮、`usage`、tiktoken 估算；可选参数见 README 表 2-3 |
| `第二章/vision_invoke.py` | 视觉：公网图片直链 + `image_url`；`deepseek-flash` |
| `第二章/vision_local_invoke.py` | 视觉：本地单图 base64 → `data:image/png;base64,...` |
| `第二章/vision_multi_invoke.py` | 视觉：本地双图对比（`图片/百度图片_龙.png` + `图片/百度图片_青龙.png`） |
| `第二章/json_invoke.py` | `response_format=json_object`：把购鞋需求转成 JSON |
| `第二章/tools_invoke.py` | Function Calling：`tools` → 本地 `find_product` → `role=tool` → 自然语言 |
| `第二章/embedding_local.py` | 本机嵌入：`BAAI/bge-m3`，`encode` 得到 1024 维向量 |
| `第二章/tts_invoke.py` | 文本转语音：`edge-tts`，音色 `zh-CN-XiaoxiaoNeural`，输出 `tts_hello.mp3` |
| `第二章/stt_invoke.py` | 语音转文本：SenseVoice Small 转写 `tts_hello.mp3` |
| `第二章/speech_translate_invoke.py` | 法语 mp3（edge-tts）→ faster-whisper 原文转写 / 译成英文 |
| `第三章/journalist_invoke.py` | 记者助手提示词：角色 + FACTS / TONE / LENGTH / STYLE；`deepseek-flash` |
| `第三章/transcript_summary_invoke.py` | 读 `transcript.txt`，让模型摘要视频转写文稿 |
| `第三章/document_summary_invoke.py` | 读 `files/document1.txt`，用 JSON 返回主题和短摘要；`deepseek-flash` |
| `第三章/sentiment_invoke.py` | 用 logprobs 判亚马逊评论正负，比较 `deepseek-flash` 与 `deepseek-v4-pro` 的 ROC |
| `第三章/async_invoke.py` | `asyncio.gather` 同时流式写故事和倒数；`deepseek-flash` |
| `第三章/video_summary_invoke.py` | OpenCV 每 50 帧抽 1 张，`deepseek-flash` 看图写两句摘要 |
| `第三章/data_service.py` | PDF 分块嵌入后写入 Redis，再按问题做 KNN 向量搜索；模型 `BAAI/bge-m3` |
| `第三章/intent_service.py` | 从用户问题抽出关键词，不回答问题；`deepseek-flash` |
| `第三章/response_service.py` | 只根据检索到的事实回答问题；`deepseek-flash` |
| `第三章/run.py` | 串起嵌入、关键词、Redis 检索和回答；默认 `ExplorersGuide.pdf` |
| `第三章/whisper_transcribe.py` | 本地 faster-whisper `base` 把音频转成文字 |
| `第三章/state_machine.py` | 状态机：意图分类、回答、追问，或执行写邮件；停在 MORE 时下一句接在同一段历史上；`deepseek-flash` |
| `第三章/assistant_ui.py` | Gradio：麦克风 → faster-whisper 转写 → 状态机 |
| `第四章/chat_completion.py` | 4.1 提示工程的单轮封装：角色、上下文、任务、思维链和 JSON；默认 `deepseek-flash`、温度 0 |
| `第四章/promptor.py` | 审查者、提问者、提示词生成者轮流改提示词；提问者返回 JSON；`deepseek-flash` |
| `第五章/与书的差异.md` | 2026-12-18 停在 5.3 GPT-4 插件。已对照开篇到 5.3。下次从 5.3 的下一小节继续 |
| `第五章/llama_index_weaviate.py` | 5.2.3：同一本 PDF 写入本机 Weaviate 集合 `BlogPost`。嵌入是本机 `bge-m3`，回答是 `deepseek-flash`。未使用书上的 `weaviate.Client`、GPT-4 和 `OpenAIEmbedding`。2026-12-18 写入 50 条，问林克衣服颜色，回答是绿色 |
| `第五章/llama_index_rag.py` | 5.2.1：`ExplorersGuide.pdf` 用 LlamaIndex 建索引。嵌入是本机 `bge-m3`，回答是 `deepseek-flash`。未使用书上的 `llamaindex` 包名、`.env` 和默认的 OpenAI 嵌入。2026-12-18 问林克衣服颜色，命中页码标记 36，回答是绿色 |
| `第五章/rag_pdf.py` | 5.1.5：`ExplorersGuide.pdf` 按页用本机 `bge-m3` 嵌入，放进 `InMemoryVectorStore`。未使用书上的 `PyPDFLoader`、`OpenAIEmbeddings`、FAISS 和 `RetrievalQA`。2026-12-17 问林克传统服装颜色，命中第 35 页（从 0 数），回答是绿色 |
| `第五章/conversation.py` | 5.1.4：书上的两句对话。未使用 `ConversationChain`。`deepseek-flash` 把上一轮留在 `messages` 里重发。2026-12-16 第二次请求有 4 条，回答说自己是 DeepSeek 做的 AI |
| `第五章/agent_tools.py` | 5.1.3：`create_agent` 先查维基百科再 `math.sqrt`。未使用书上的 `AgentExecutor` 和 `llm-math`。本机直接请求维基百科返回 403，工具改读同一篇页面。2026-12-16 跑通：南非，2024 年估计人口 63,015,904，平方根 7938.26。依赖 `langchain` 1.7.0 |
| `第五章/simulated_search.py` | 同一问的知识截止模拟。虚构的 2026 年桌面曲棍球世界杯只写在本地两页里，人口 62,000,000。不给工具时模型说不知道。给搜索和 `square_root` 后查到 Republic of Nandao，工具返回 7874.01 |
| `第五章/dynamic_prompt.py` | 5.1.2：`PromptTemplate` 填入 `{question}` 后调用 `deepseek-flash`。未使用书上的 `LLMChain`。2026-12-15 跑通：2016 年奥运会在巴西，首都 Brasília，约 310 万。依赖 `langchain-openai` 1.8.10、`langchain-core` 1.9.5 |
| `第四章/finetune/` | 4.2 微调：`train.jsonl` 29 条、`valid.jsonl` 9 条。`run_finetune.py --submit` 对 `qwen3-8b` 做 LoRA（`efficient_sft`），批次 8，不开混合数据。`ft-202612081030-ded7` 因验证集 6 条小于批次而失败。`ft-202612081055-2373` 于 2026-12-08 训练成功，消耗 7983 Token，产出模型 `qwen3-8b-ft-202612081055-2373`。再跑一次会再扣一次训练费。该模型已按 Token 部署，`call_model.py` 用模型 Code `qwen3-8b-5a8218013e68` 调用。`plot_loss.py` 从任务日志画出 12 步的训练损失和验证损失，图在 `loss.png` |
| `ai应用工程师培训/deepseek_chat_ui.py` | Gradio 多轮对话：文字和图片，可切换 `deepseek-flash` / `deepseek-v4-pro`，思考过程留在页面上 |
| `ai应用工程师培训/大模型流式问答Web/` | FastAPI 流式多模态问答页：设置多家模型、图片 URL/本地图、历史 JSON、天空蓝等主题 |
| `ai应用工程师培训/` | AI 应用工程师培训期间的练习目录，与书中第二、三、四章示例分开 |

图像 API（生成 / 编辑 / 变体）记在 Notion，没有示例脚本。OpenAI 现用 `gpt-image-2.5-flare` 与 `gpt-image-2.5-sunburst`，书上的 DALL·E 已从 API 下线。

### 视觉输入（第二章）

书中多模态写法：`messages[].content` 为数组，同时放文字和图片。

| 要求 | 说明 |
|------|------|
| 模型 | `deepseek-flash`（支持 Vision） |
| 公网 URL | 必须是图片直链（如 `.png`/`.jpg`），不能是 wiki/百度搜索详情页 → `vision_invoke.py` |
| 本地单图 | `b64encode` 后写成 `data:image/png;base64,...` → `vision_local_invoke.py` |
| 本地多图 | 同一 `content` 数组里放多个 `image_url` → `vision_multi_invoke.py` |
| `detail` | 可选：`low` / `high` / `auto` 等，影响清晰度与费用 |

## 关键概念（备忘）

### `chat.completions.create`

真正「问模型、拿回答」靠的就是 `create`。最少两个参数：

| 参数 | 是否必需 | 含义 |
|------|----------|------|
| `model` | 必需 | 用哪个模型，如 `deepseek-flash` |
| `messages` | 必需 | 这次请求里模型能看到的整段对话 |
| 见下方「可选参数」 | 可选 | 微调行为、成本、流式等 |

### 可选参数（书表 2-3）

| 参数 | 类型 | 含义 |
|------|------|------|
| `response_format` | 对象 | `{"type":"json_object"}` 强制 JSON 输出；`messages` 里也要明确要求输出 JSON |
| `logprobs` | 布尔 | 是否返回每个输出词元的对数概率（见书第 3 章 / Cookbook） |
| `tools` | 数组 | 可用工具列表；书写时主要是 function calling（书 2.5.5） |
| `tool_choice` | 字符串或对象 | `none` 普通回答；指定 function 强制调用；`auto` 由模型选 |
| `temperature` | 浮点 0～2，默认 1 | 越高越随机；`0` 更稳（近似确定性，不保证完全相同） |
| `top_p` | 浮点，默认 1 | 核采样：只考虑概率质量累计到 `top_p` 的词元；常与 temperature 二选一调 |
| `n` | 整数，默认 1 | 一次生成几条候选；`temperature=0` 时多条往往很像 |
| `seed` | 整数 | 提高可复现性（书中注明当时仍偏试验，不保证） |
| `stream` | 布尔，默认 False | `True` 时流式返回，类似 ChatGPT 打字效果 |
| `max_tokens` | 整数 | 限制本次**输出**最长词元数，利于控成本；输入+输出仍受模型上下文上限约束 |

DeepSeek 不一定支持表中每一项，以 [DeepSeek API 文档](https://api-docs.deepseek.com/) 为准。入门优先试：`temperature`、`stream`、`max_tokens`。

```python
client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_CODE_KEY"),
    base_url="https://api.deepseek.com",
)
client.chat.completions.create(model="...", messages=[...])
```

### `messages` 与无状态

API **不会**记住上一次请求。每次 `create` 都是独立调用。

多轮聊天必须自己维护历史，每次重发完整 `messages`（旧对话 + 新问题）。只发「What is it?」而没有上一句 `assistant`，模型不知道 `it` 指什么。

| role | 谁写的 | 干什么 |
|------|--------|--------|
| `system` | 开发者 | 人设/规则，通常放最前，可省略 |
| `user` | 用户 | 提问、指令 |
| `assistant` | 模型（或你模拟的历史回复） | 历史回答；不塞回去就等于没发生过 |
| `tool` | 工具结果 | 函数调用场景；入门可先不管 |

自己做聊天时的思路：

```text
第1轮：messages = [system?, user1] → 得到 reply1
第2轮：messages = [system?, user1, assistant(reply1), user2] → 得到 reply2
第3轮：再追加 assistant(reply2) + user3 …
```

### 换模型

改 `model` 字符串即可，`base_url` / `api_key` 不用动。

| model | 含义 |
|-------|------|
| `deepseek-flash` | V4.1-Flash，更快更便宜（当前示例） |
| `deepseek-v4-pro` | V4 Pro，更强更贵 |

文档：[Models & Pricing](https://api-docs.deepseek.com/quick_start/pricing)

换模型 ≠ 开/关思考。思考是额外参数（以官方 Thinking Mode 文档为准）。

`base_url`：`https://api.deepseek.com`

### tiktoken（词元估算）

书中建议：调用端点前用 [tiktoken](https://github.com/openai/tiktoken) 估算字符串有多少 token，从而估成本和是否超上下文。

```bash
python -m pip install tiktoken
```

```python
import tiktoken

enc = tiktoken.encoding_for_model("gpt-3.5-turbo")
tokens = enc.encode("Hello, 你好")
print(len(tokens))           # 词元个数
print(enc.decode(tokens))    # 解码回文本
```

聊天请求除了正文，还有 `role` 等开销，粗算时每条消息再加点固定 token。

注意：DeepSeek **不是**同一套分词器。`tiktoken` 适合练书里的概念；对 DeepSeek 计费只能近似，以官方用量/文档为准。

### 嵌入与语音

DeepSeek 只有对话（含视觉、JSON、工具调用）。嵌入、审核、语音、生图都要另找。

| 书上 | 本仓库 |
|------|--------|
| Embeddings | `embedding_local.py`：本机 `BAAI/bge-m3`，1024 维。不同模型的向量不要混着比 |
| `audio.speech`（tts-1） | `tts_invoke.py`：`edge-tts`，音色 `zh-CN-XiaoxiaoNeural` |
| `audio.transcriptions`（whisper-1） | `stt_invoke.py`：SenseVoice Small，转写中文 |
| `audio.translations`（whisper-1） | `speech_translate_invoke.py`：faster-whisper，`task="translate"` 译成英文 |

法语演示句转写与原文一致。英译实测是 “Mathematics are a fundamental science.”，书上是 is。SenseVoice 不能把语音译成英文。

审核端点没有免费平替，未写示例。旧的文本补全端点 DeepSeek 不支持，示例已删。

### 图像 API

书上三种：生成（提示词出图）、编辑（按提示词改原图）、变体（保持主题换画法）。撰写时编辑和变体只有 DALL·E 2。

现在 OpenAI 的模型是 `gpt-image-2.5-flare`（更快）和 `gpt-image-2.5-sunburst`（画质和改图更好）。`dall-e-2`、`dall-e-3` 已于 2026-05-12 下线。

国内没有三项都免费、还能直连的接口。通义万相能生成和编辑，付费。2026-08-21 硅基流动价格页上 `Kwai-Kolors/Kolors` 按张免费（要实名、有限额，用前再核对）。本机可用 Z-Image-Turbo，没有独显会很慢。详情在 Notion 的 2026-09-23 一节。
