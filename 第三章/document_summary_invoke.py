"""书中第 3 章文档摘要示例（原 gpt-3.5-turbo）→ DeepSeek。

读一份文档，抽出主题并写成短摘要，用 JSON 返回。
书中路径是 ./files/document1.txt，并且用 dotenv 读取 OpenAI 密钥。
这里改为同目录 files/document1.txt，密钥用环境变量 DEEPSEEK_API_CODE_KEY。
response_format 要求模型只返回 JSON。提示词里已经写了 json 和字段结构。

运行：
  conda activate ai_code
  python 第三章/document_summary_invoke.py
"""
import os
from pathlib import Path

from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_CODE_KEY"),
    base_url="https://api.deepseek.com",
)

document_path = Path(__file__).resolve().parent / "files" / "document1.txt"
with open(document_path, "r", encoding="utf-8") as file:
    document = file.read()

prompt = """You are a documentarian. Your role is to analyze documents,
extract the main topics, and generate a short summary.
Use a JSON format to provide the information, with the following structure:
{
    "topics": ["topic1", "topic2", "topic3"],
    "summary": "The summary of the document"
}
"""

response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[{"role": "user", "content": f"{prompt} Document: {document}"}],
    response_format={"type": "json_object"},
)
print(response.choices[0].message.content)
