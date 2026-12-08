"""调用已经部署好的千问微调模型。

model 用专属部署页面上的模型 Code，不是 qwen3-8b，也不是训练任务号。
密钥用环境变量 DASHSCOPE_API_KEY，不要用 DeepSeek 的密钥。
按调用的 Token 计费。关掉思考，输出按非思考单价计。

运行：
  conda activate ai_code
  python 第四章/finetune/call_model.py
"""
import os
import sys

from openai import OpenAI

# 部署列表「模型Code」列的完整值。
MODEL = "qwen3-8b-5a8218013e68"
SYSTEM = "你是午餐建议助手。根据用户的限制，只输出三行：菜名、理由、用时。不要写做法，不要追问。"


def main():
    if not os.environ.get("DASHSCOPE_API_KEY"):
        sys.exit("缺少环境变量 DASHSCOPE_API_KEY。先 source ~/.zshrc")

    client = OpenAI(
        api_key=os.environ["DASHSCOPE_API_KEY"],
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "乳糖不耐，晚饭想喝热汤"},
        ],
        extra_body={"enable_thinking": False},
    )
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
