"""书中第 3 章情感分析（原 notebook，gpt-3.5-turbo 与 gpt-4）→ DeepSeek。

模型只回答 positive 或 negative。logprobs 给出第一个 token 上各个词的对数概率，
exp 之后再归一化，得到这条评论为正、为负的概率。
用这批概率和人工标注画 ROC，并按 0.5 算准确率。

书里各抽 100 条，比较 GPT-3.5 和 GPT-4。
这里各抽 10 条，比较文档中的 deepseek-flash 与 deepseek-v4-pro。
默认会开启思考，第一条 token 就不是情感词，所以关掉思考。
概率缓存在同目录的 pickle 里，同样本重复运行不会再次请求。

运行：
  conda activate ai_code
  python 第三章/sentiment_invoke.py
"""
import os
import pickle
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from openai import OpenAI
from sklearn.metrics import auc, roc_curve

client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_CODE_KEY"),
    base_url="https://api.deepseek.com",
)

HERE = Path(__file__).resolve().parent
DATA_URL = "https://raw.githubusercontent.com/pycaret/pycaret/master/datasets/amazon.csv"
# 书中是每个类别 100 条。10 条足够把 ROC 跑出来，也控制接口次数。
SAMPLE_PER_CLASS = 10
MODELS = ("deepseek-flash", "deepseek-v4-pro")

SYSTEM_PROMPT = """You are an expert in sentiment analysis. You will receive a text that you have to classify.
- if the text is positive, then return 'positive'
- if the text is negative, then return 'negative'
Return only 'positive' or 'negative'.
The output should have 8 characters and all in lowercase. No other values are allowed!
"""


def get_prob(api_response, target_class):
    """第一个输出 token 的 top_logprobs 里，目标词的概率。没有这个词就当作 0。"""
    top_logprobs = api_response.choices[0].logprobs.content[0].top_logprobs
    prob = [np.exp(x.logprob) for x in top_logprobs if x.token == target_class]
    if len(prob) == 0:
        return 0
    return prob[0]


def sentimental_classif(text, model):
    api_response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        temperature=0,
        logprobs=True,
        top_logprobs=5,
        max_tokens=8,
        extra_body={"thinking": {"type": "disabled"}},
    )
    prob_positive = get_prob(api_response, "positive")
    prob_negative = get_prob(api_response, "negative")
    sum_prob = prob_positive + prob_negative
    if sum_prob == 0:
        return 0.5, 0.5
    return prob_positive / sum_prob, prob_negative / sum_prob


def make_exp(model, target_file, reviews):
    if target_file.is_file():
        with open(target_file, "rb") as file:
            res = pickle.load(file)
    else:
        res = []
        for i, text in enumerate(reviews, start=1):
            print(f"{model} {i}/{len(reviews)}")
            res.append(sentimental_classif(text, model))
        with open(target_file, "wb") as file:
            pickle.dump(res, file)
    return pd.DataFrame(res, columns=["prob_positive", "prob_negative"])


def load_reviews():
    df = pd.read_csv(DATA_URL)
    negative = df[df.Positive == 0].sample(SAMPLE_PER_CLASS, random_state=42)
    positive = df[df.Positive == 1].sample(SAMPLE_PER_CLASS, random_state=42)
    return pd.concat([negative, positive]).reset_index(drop=True)


if __name__ == "__main__":
    # 书中先用一句话看 top_logprobs，再跑整批评论。
    demo = sentimental_classif("Today I have dinner plans.", MODELS[0])
    print(f"示例「Today I have dinner plans.」 positive={demo[0]:.4f} negative={demo[1]:.4f}")

    reviews = load_reviews()
    curves = []
    for model, color in zip(MODELS, ("orange", "blue")):
        cache = HERE / f"probabilities_{model}_n{SAMPLE_PER_CLASS}.pkl"
        probabilities = make_exp(model, cache, reviews["reviewText"])
        fpr, tpr, _ = roc_curve(reviews["Positive"], probabilities["prob_positive"])
        roc_auc = auc(fpr, tpr)
        predicted = probabilities["prob_positive"].apply(lambda x: 1 if x >= 0.5 else 0)
        accuracy = (predicted == reviews["Positive"]).mean()
        print(f"{model} AUC={roc_auc:.4f} accuracy={accuracy:.4f}")
        curves.append((fpr, tpr, roc_auc, color, model))

    plt.figure()
    for fpr, tpr, roc_auc, color, model in curves:
        plt.plot(fpr, tpr, color=color, lw=2, label=f"ROC curve {model} (area = {roc_auc:.4f})")
    plt.plot([0, 1], [0, 1], color="navy", lw=2, linestyle="--")
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("Receiver Operating Characteristic (ROC)")
    plt.legend(loc="lower right")
    figure_path = HERE / "sentiment_roc.png"
    plt.savefig(figure_path, bbox_inches="tight")
    print(f"ROC 图: {figure_path}")
