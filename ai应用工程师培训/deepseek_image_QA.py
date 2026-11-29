import base64
import os
from openai import OpenAI

client = OpenAI(
     api_key=os.environ.get('DEEPSEEK_API_CODE_KEY'),
    base_url="https://api.deepseek.com",
    )

with open("/Users/xzc/Documents/ai_code_project/图片/百度图片_龙.png", "rb") as f:
    b64 = base64.b64encode(f.read()).decode("utf-8")

response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "这张图片里面有什么？经过分析，做一个诗，注意押韵。"},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                },
            ],
        },
    ],
)
print(response.choices[0].message.content)