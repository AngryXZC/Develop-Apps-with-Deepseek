# Please install OpenAI SDK first: `pip3 install openai`
import os,time
from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get('DEEPSEEK_API_CODE_KEY'),
    base_url="https://api.deepseek.com",
)

t_start = time.time()
response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[
        {"role": "system", "content": "你是一个同声传译的中译英专家，无论用户问什么问题，不是回答用户的问题，而是直接翻译成英文，然后返回给用户。"},
        {"role": "user", "content": "北京有什么好吃的？"},
    ],
    stream=False,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}},
)

t_end = time.time()
print(f"Time taken: {t_end - t_start} seconds")
print(response.choices[0].message.content)