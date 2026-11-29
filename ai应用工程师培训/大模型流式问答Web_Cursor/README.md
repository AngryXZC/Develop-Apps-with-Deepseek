# 多模态流式问答

浏览器里的多轮对话页。文字和图片一起发给 OpenAI 兼容接口，回答以流式返回。思考过程和正文用不同的底色、字号分开显示。

## 技术

- 后端：Python、FastAPI、Uvicorn、OpenAI Python SDK
- 前端：HTML、CSS、JavaScript。Markdown 用 marked，公式用 KaTeX，输出经 DOMPurify 后再插入页面
- 对话接口无状态。每次请求由页面带上完整 `messages`。DeepSeek 的思考开关按官方文档放在 `extra_body`，打开时同时传 `reasoning_effort=high`
- 图片用 `image_url`：本地文件在浏览器里变成 data URL，网络图片直接传 http(s) 地址

## 运行

在项目根目录、已安装依赖的 `ai_code` 环境中：

```bash
conda activate ai_code
python -m pip install -r "ai应用工程师培训/大模型流式问答Web/requirements.txt"
python "ai应用工程师培训/大模型流式问答Web/server.py"
```

浏览器打开 http://127.0.0.1:8766 。

DeepSeek 的密钥放在本目录 `.env`。可以是 `DEEPSEEK_API_KEY=...`，也可以是单独一行 `sk-...`。页面里 DeepSeek 的 API Key 留空时，服务器用这个文件，不会把密钥下发到浏览器。

## 页面

- 右上角「设置」：选择 DeepSeek、Kimi、GLM、Qwen、Minimax、Step、Mimo、Longcat、doubao、ERNIE、Claude、GPT、Gemini、Grok、MuseSpark、Minstral 或自定义。选中后填入该厂商公开文档中的 URL 和 ModelName，DeepSeek 默认是 `https://api.deepseek.com` 和 `deepseek-flash`。「测试连接」发一条很短的请求，用来核对密钥。
- 输入区可以打字、打开本地图片，或粘贴图片 URL，并在发送前预览。
- 思考模式默认打开。DeepSeek 会按官方参数开启思考；其他厂商不额外加这组参数。只要响应里有 `reasoning_content`，页面就会用较小字号和另一块底色显示。
- 左侧是历史对话。可以新建、点开、删除、保存当前、保存全部、从 JSON 加载。加载时按对话 id 合并，不会无条件清掉还没导出的对话。
- 主题默认天空蓝，还可以换成墨蓝、暖纸、松绿。

模型 ID 会随厂商更新。豆包要填火山方舟里的推理接入点 ID。连接失败时，先改 ModelName 再测一次。

## 历史 JSON

```json
{
  "version": 1,
  "exportedAt": "2026-11-26T00:00:00.000Z",
  "conversations": [
    {
      "id": "…",
      "title": "第一句提问",
      "updatedAt": "2026-11-26T00:00:00.000Z",
      "messages": [
        {"role": "user", "text": "这张图里有什么？", "images": [{"url": "https://example.com/a.png"}]},
        {"role": "assistant", "text": "…", "reasoning": "…", "error": ""}
      ]
    }
  ]
}
```
