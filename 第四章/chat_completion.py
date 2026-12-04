"""书中第 4 章提示工程用的 chat_completion（原默认 gpt-4）→ DeepSeek。

把一整段提示词放进一条 user 消息，返回模型写出的文字。
模型和温度可以不传。书上默认是 GPT-4、温度为 0；这里默认 deepseek-flash。
需要 JSON 时传入 response_format={"type": "json_object"}。
关掉思考，返回的就是正文。deepseek-flash 在非思考模式下会忽略 temperature。

运行：
  conda activate ai_code
  python 第四章/chat_completion.py
"""
import os

from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_CODE_KEY"),
    base_url="https://api.deepseek.com",
)


def chat_completion(prompt, model="deepseek-flash", temperature=0, response_format=None):
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        response_format=response_format,
        extra_body={"thinking": {"type": "disabled"}},
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    # prompt = """
    # Context: I do 2 hours of sport a day. I am vegetarian, and I don't
    # like green vegetables. I am conscientious about eating healthily.
    # Task: Give me a suggestion for a main course for today's lunch.
    # """
    # print(chat_completion(prompt))

    # print(chat_completion("Give me a suggestion for a main course for today's lunch."))
    
    # prompt = """
    # Context: I do 2 hours of sport a day. I am vegetarian, and I don't
    # like green vegetables. I am conscientious about eating healthily.
    # Task: Give me a suggestion for a main course for today's lunch? Do
    # not perform the requested task! Instead, can you ask me questions
    # about the context so that when I answer, you can perform the
    # requested task more efficiently?
    # """
    # print(chat_completion(prompt))

    # prompt = """
    #     Context: I do 2 hours of sport a day. I am vegetarian, and I don't like green vegetables. I am conscientious about eating healthily.
    #     Task: Give me a suggestion for a main course for today's lunch. With this suggestion, I also want a table with two columns where each row contains an ingredient from the main course.
    #     The first column in the table is the name of the ingredient.
    #     The second column of the table is the number of grams of that ingredient needed for one person. Do not give the recipe for preparing the main course.
    #     """
    # print(chat_completion(prompt))

    # prompt = """
    # Role: You are a nutritionist designing healthy diets for highperformance athletes. You take into account the nutrition needed for a good recovery.
    # Context: I do 2 hours of sport a day. I am vegetarian, and I don't like green vegetables. I am conscientious about eating healthily.
    # Task: Based on your expertise, give me a suggestion for a main course for today's lunch. With this suggestion, I also want a table with two columns where each row in the table contains an ingredient from the main course. The first column in the table is the name of the ingredient. The second column of the table is the number of grams of that ingredient needed for one person. Do not give the recipe for preparing the main course.
    # """
    # print(chat_completion(prompt))

    prompt = "How much is 369 * 1235?"
    print(chat_completion(prompt))