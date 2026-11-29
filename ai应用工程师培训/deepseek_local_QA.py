# Please install OpenAI SDK first: `pip3 install openai`
import os,time
from openai import OpenAI

client = OpenAI(
    api_key="not-need",
    base_url="http://localhost:18000/v1",
)

t_start = time.time()
stream = client.chat.completions.create(
    model="qwen7b",
    messages=[
        {"role": "system", "content": "你是一个对人类有益的大模型，能够正确、完整、专业的回答用户的问题。"},
        {"role": "user", "content": "写一个关于五台山和大模型的童话故事，要求新颖，不要简单的才子佳人，不超过800字。"},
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