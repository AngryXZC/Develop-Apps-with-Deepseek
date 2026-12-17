"""5.1.3 的橄榄球问题。书上用 AgentExecutor、wikipedia 包和 llm-math。

这里用 create_agent。查资料的工具先请求维基百科；本机若得到 403，再读同一篇页面的正文。
开平方用 math.sqrt，不执行模型写的 Python。模型是 deepseek-flash。
密钥是 DEEPSEEK_API_CODE_KEY。

运行：
  conda activate ai_code
  python -m pip install langchain
  python 第五章/agent_tools.py
"""
import json
import math
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

WIKI_HEADERS = {
    "User-Agent": "ai_code_project-chapter5/1.0 (local study script) Python-urllib",
    "Accept": "application/json",
}


def wiki_summary(query: str) -> str:
    """Look up an English Wikipedia page and return a short extract."""
    title = query.strip().replace(" ", "_")
    direct = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title)
    try:
        page = _get_json(direct)
        extract = page.get("extract") or "没有摘要"
        return f"{page.get('title', title)}\n{extract}"
    except urllib.error.HTTPError as exc:
        if exc.code != 403:
            return f"维基百科返回 {exc.code}"
    except urllib.error.URLError as exc:
        return f"没有查到条目：{exc}"
    return _wiki_via_reader(title)


def square_root(value: str) -> str:
    """Return the square root of one non-negative number. Commas are allowed."""
    cleaned = value.replace(",", "").replace(" ", "")
    try:
        number = float(cleaned)
    except ValueError:
        return "请只传入一个数字"
    if number < 0:
        return "需要大于或等于 0 的数"
    return f"{math.sqrt(number):.2f}"


def _wiki_via_reader(title):
    url = "https://r.jina.ai/https://en.wikipedia.org/wiki/" + urllib.parse.quote(title)
    try:
        payload = _get_json(url)
        text = payload["data"]["content"]
    except (urllib.error.URLError, TimeoutError, KeyError, TypeError) as exc:
        return f"没有读到页面：{exc}"
    plain = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    plain = re.sub(r"\[\]\([^)]*\)", "", plain)
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", plain)
    plain = re.sub(r"\n{3,}", "\n\n", plain).strip()
    head = plain[:900]
    population = _population_line(plain)
    if population and population not in head:
        return f"{title}\n{head}\n{population}"
    return f"{title}\n{head}"


def _population_line(text):
    match = re.search(r"20\d\d estimate\D{0,40}(\d{1,3}(?:,\d{3})+)", text)
    if not match:
        return ""
    return match.group(0).replace("\n", " ")


def _get_json(url):
    request = urllib.request.Request(url, headers=WIKI_HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


llm = ChatOpenAI(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_CODE_KEY"],
    base_url="https://api.deepseek.com",
    extra_body={"thinking": {"type": "disabled"}},
)
agent = create_agent(
    model=llm,
    tools=[wiki_summary, square_root],
    system_prompt=(
        "Answer the question with the tools. "
        "Look up facts on Wikipedia. Do not guess a population. "
        "Pass only a number to square_root."
    ),
)

question = """What is the square root of the population of the
country that won the 2023 Rugby World Cup?
"""

if __name__ == "__main__":
    result = agent.invoke(
        {"messages": [{"role": "user", "content": question}]},
        config={"recursion_limit": 12},
    )
    for message in result["messages"]:
        tool_calls = getattr(message, "tool_calls", None)
        if tool_calls:
            for call in tool_calls:
                print(f"工具 {call['name']} {call['args']}")
        elif message.type == "tool":
            print(f"观察 {message.name}: {message.content}")
        elif message.type == "ai" and message.content:
            print(message.content)
