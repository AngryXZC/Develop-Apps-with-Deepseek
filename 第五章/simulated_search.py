"""模拟书上「模型不知道，只能搜索」的那一问。

2023 年橄榄球世界杯的结果，现在的模型往往已经知道，搜维基百科看不出这个差别。
这里换成一场虚构比赛，冠军和人口只写在本地的两页里。先不给工具问一次，再交给智能体。
人口写成 62,000,000，是为了和书上那次开平方用的数相同。平方根用 math.sqrt。

运行：
  conda activate ai_code
  python 第五章/simulated_search.py
"""
import math
import os
import re

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

PAGES = [
    (
        "2026 Table Hockey World Cup",
        "The 2026 Table Hockey World Cup was won by the Republic of Nandao. "
        "This page exists only in this local simulation.",
    ),
    (
        "Republic of Nandao",
        "The Republic of Nandao is a fictional country used in this exercise. "
        "Its population in the simulation is 62,000,000.",
    ),
]

QUESTION = """What is the square root of the population of the country
that won the 2026 Table Hockey World Cup?
"""


def search(query: str) -> str:
    """Search the local simulation pages. They are the only source for this tournament and its population."""
    words = re.findall(r"[A-Za-z0-9]+", query.lower())
    best_score = 0
    best_page = ""
    for title, body in PAGES:
        haystack = f"{title} {body}".lower()
        score = sum(1 for word in words if word in haystack)
        if score > best_score:
            best_score = score
            best_page = f"{title}\n{body}"
    if best_score == 0:
        return "没有查到"
    return best_page


def square_root(value: str) -> str:
    """Return the square root of one non-negative number. Commas are allowed."""
    try:
        number = float(value.replace(",", "").replace(" ", ""))
    except ValueError:
        return "请只传入一个数字"
    if number < 0:
        return "需要大于或等于 0 的数"
    return f"{math.sqrt(number):.2f}"


def _print_steps(messages):
    for message in messages:
        tool_calls = getattr(message, "tool_calls", None)
        if tool_calls:
            for call in tool_calls:
                print(f"工具 {call['name']} {call['args']}")
        elif message.type == "tool":
            print(f"观察 {message.name}: {message.content}")
        elif message.type == "ai" and message.content:
            print(message.content)


llm = ChatOpenAI(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_CODE_KEY"],
    base_url="https://api.deepseek.com",
    extra_body={"thinking": {"type": "disabled"}},
)

if __name__ == "__main__":
    print("--- 不给工具 ---")
    alone = llm.invoke(
        [
            {
                "role": "system",
                "content": "If you do not know a fact, say you do not know. Do not invent a country or a population.",
            },
            {"role": "user", "content": QUESTION},
        ]
    )
    print(alone.content)

    print("--- 本地搜索加开平方 ---")
    agent = create_agent(
        model=llm,
        tools=[search, square_root],
        system_prompt=(
            "You do not know this tournament. "
            "Use search for the winner and the population. "
            "Pass that population to square_root. Do not calculate it yourself."
        ),
    )
    result = agent.invoke(
        {"messages": [{"role": "user", "content": QUESTION}]},
        config={"recursion_limit": 12},
    )
    _print_steps(result["messages"])
