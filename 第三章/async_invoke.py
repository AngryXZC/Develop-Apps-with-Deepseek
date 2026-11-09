"""书中第 3 章异步示例（原 gpt-4、AsyncOpenAI）→ DeepSeek。

asyncio.gather 同时做两件事：流式写下 10 行故事，以及每秒倒数一次。
故事的字是边生成边打印的，不必等整段写完。
模型：deepseek-flash；密钥：环境变量 DEEPSEEK_API_CODE_KEY。
关掉思考，流里出来的才是故事正文。

运行：
  conda activate ai_code
  python 第三章/async_invoke.py
"""
import asyncio
import os

from openai import AsyncOpenAI

client = AsyncOpenAI(
    api_key=os.environ.get("DEEPSEEK_API_CODE_KEY"),
    base_url="https://api.deepseek.com",
)


async def async_call():
    stream = await client.chat.completions.create(
        model="deepseek-flash",
        messages=[
            {
                "role": "user",
                "content": "Write a 10 line story for my 5 year old.",
            }
        ],
        stream=True,
        extra_body={"thinking": {"type": "disabled"}},
    )

    async for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content is not None:
            print(chunk.choices[0].delta.content, end="", flush=True)


async def countdown():
    for i in range(10, 0, -1):
        print(f"\nCountdown: {i}", flush=True)
        await asyncio.sleep(1)


async def main():
    await asyncio.gather(async_call(), countdown())


if __name__ == "__main__":
    asyncio.run(main())
    print()
