"""5.1.4 记忆。书上用 ConversationChain，把历史拼进一条补全提示词。

deepseek-flash 是聊天模型。这里把每一轮的问题和回答留在 messages 里，下次整表重发。
密钥是 DEEPSEEK_API_CODE_KEY。

运行：
  conda activate ai_code
  python 第五章/conversation.py
"""
import os

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_CODE_KEY"],
    base_url="https://api.deepseek.com",
    extra_body={"thinking": {"type": "disabled"}},
)
messages = [
    SystemMessage(
        content=(
            "The following is a friendly conversation between a human and an AI. "
            "If the AI does not know the answer, it says it does not know."
        )
    )
]


def say(text):
    messages.append(HumanMessage(content=text))
    print(f"--- 这次发送 {len(messages)} 条 ---")
    for message in messages:
        print(f"{message.type}: {message.content}")
    reply = llm.invoke(messages)
    messages.append(reply)
    print(reply.content)
    print()


if __name__ == "__main__":
    say("Hello")
    say("Can I ask you a question? Are you an AI?")
