import base64
import time
from pathlib import Path

from openai import OpenAI

client = OpenAI(
    api_key="not-need",
    base_url="http://localhost:18000/v1",
)

IMAGE_PATH = Path(__file__).resolve().parent.parent / "图片" / "百度图片_龙.png"

if not IMAGE_PATH.is_file():
    raise FileNotFoundError(f"找不到本地图片: {IMAGE_PATH}")

with open(IMAGE_PATH, "rb") as f:
    b64 = base64.b64encode(f.read()).decode("utf-8")

data_url = f"data:image/png;base64,{b64}"

t_start = time.time()
stream = client.chat.completions.create(
    model="qwen7b",
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "这张图片里面有什么？经过分析，做一个诗，注意押韵。"},
                {
                    "type": "image_url",
                    "image_url": {"url": data_url},
                },
            ],
        },
    ],
    stream=True,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}},
)

for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)

print()
print(f"Time taken: {time.time() - t_start} seconds")
