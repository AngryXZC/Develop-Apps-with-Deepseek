"""5.1.2 动态提示词。书上是 LLMChain + gpt-3.5-turbo，这里用模板填空后调用 deepseek-flash。

运行：
  conda activate ai_code
  python -m pip install langchain-openai
  python 第五章/dynamic_prompt.py
"""
import os

from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

template = """Question: {question} Let's think step by step.
Answer: """
prompt = PromptTemplate(template=template, input_variables=["question"])

llm = ChatOpenAI(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_CODE_KEY"],
    base_url="https://api.deepseek.com",
    extra_body={"thinking": {"type": "disabled"}},
)
chain = prompt | llm

question = """ What is the population of the capital of the country
where the Olympic Games were held in 2016? """
response = chain.invoke({"question": question})
print(response.content)