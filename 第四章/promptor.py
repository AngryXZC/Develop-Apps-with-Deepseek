"""书中第 4 章 Promptor（原 gpt-4 / gpt-4-1106-preview）→ DeepSeek。

三个智能体轮流改同一条提示词：审查者打分，提问者用 JSON 问用户，
提示词生成者按回答重写。循环最多 3 次，用户输入 y 就停。
提示词里仍把 Promptor 和 GPT 写成两个实体，这样生成的提示词可以出现 “GPT”。
真正被调用的模型是 deepseek-flash，经同目录 chat_completion 发出。
提问者要求 JSON。解析失败时问题列表为空，本轮继续。

运行：
  conda activate ai_code
  python 第四章/promptor.py
"""
import json

from chat_completion import chat_completion


def promptor(initial_prompt, max_nb_iter=3):
    print(f"Your initial prompt: {initial_prompt}")

    prompt_initialization = """
    Your name is now 'Promptor' and that is how I will address you from now on. Promptor and GPT are separate and distinct entities. You are an expert in prompt engineering and large language models. A good prompt should assign one or many roles to GPT, define a clear context and task, and clarify expected output. You know and use many prompt techniques such as Few-Shot Learning, Prompt Chaining, Shadow Prompting, ... I want you to be my personal prompt creator expert. You, Promptor, are responsible for creating good prompts for GPT.
    """

    current_prompt = initial_prompt
    questions_answers = ""
    for i in range(max_nb_iter):

        print(f"Loop {i+1}")
        reviews = the_reviewer(prompt_initialization, current_prompt)
        questions_answers = the_questioner(
            prompt_initialization, current_prompt, reviews,
            questions_answers)
        current_prompt = the_prompt_maker(
            prompt_initialization, current_prompt, reviews,
            questions_answers)

        print(f"\nNew current prompt: {current_prompt}\n\n")
        keep = input("Do you want to keep this prompt (y/n)? ")
        if keep == "y":
            break

    return current_prompt


def the_reviewer(prompt_initialization, current_prompt):

    prompt_reviewer = prompt_initialization + "\n\n"
    prompt_reviewer += f"This is my prompt: {current_prompt}\n\n"
    prompt_reviewer += """
    Task: Provide a detailed, rigorous critique of my prompt.
    To do this, first start by giving my prompt a score from 0 to 5
    (0 for poor, 5 for very optimal), and then write a short paragraph
    detailing improvements that would make my prompt a perfect prompt
    with a score of 5."""
    reviews = chat_completion(prompt_reviewer)

    return reviews


def the_questioner(
        prompt_initialization, current_prompt, reviews,
        questions_answers):
    prompt_questioner = prompt_initialization + "\n\n"
    prompt_questioner += f"This is my prompt: {current_prompt}\n\n"
    prompt_questioner += f"A critical review of my prompt:{reviews}\n\n"
    prompt_questioner += """Task: Compile a list of maximum 4 short
    questions whose answers are indispensable for improving my prompt
    (also give examples of answers in baskets.).
    Output format: In JSON format. The output must be accepted by
    json.loads. The json format should be similar to:
    {'Questions': ['Question 1','Question 2','Question 3',
    'Question 4']}"""

    questions_json = chat_completion(
        prompt_questioner,
        response_format={"type": "json_object"})

    try:
        questions = json.loads(questions_json).get("Questions", [])
    except json.JSONDecodeError:
        print("Failed to decode questions from the model's response.")
        questions = []

    for i, question in enumerate(questions, start=1):
        answer = input(f"Question {i}: {question} ")
        questions_answers = questions_answers + \
            f"Question: {question}\nAnswer:{answer}\n\n"

    return questions_answers


def the_prompt_maker(
        prompt_initialization, current_prompt, reviews,
        questions_answers):

    prompt = prompt_initialization + "\n\n"
    prompt += f"This is my current prompt: {current_prompt}\n\n"
    prompt += f"This is critical review of my current prompt:{reviews}\n\n"
    prompt += (
        "Some questions and answers for improving my current prompt: "
        f"{questions_answers}\n\n"
    )
    prompt += """Task: With all of this information, use all of your prompt engineering expertise to rewrite my current prompt in the best possible way to create a perfect prompt for GPT with a score of 5. All the information contained in the questions and answers must be included in the new prompt. Start the prompt by assigning one or many roles to GPT, defining the context, and the task.
    Output: It's very important that you only return the new prompt for GPT that you've created, and nothing else."""

    new_prompt = chat_completion(prompt)
    return new_prompt


if __name__ == "__main__":

    '''基于用户反馈的迭代优化提示词'''
    # prompt = promptor(
    #     "Give me a suggestion for the main course for today's lunch.",
    #     max_nb_iter=3)
    prompt = promptor(
        "给我一个今天午餐的建议，接下来的提问使用中文提问",
        max_nb_iter=3)
    res = chat_completion(prompt)
    print(res)
