"""用百炼 Python SDK 提交千问 LoRA 微调。

对应书里的上传文件和创建微调任务，客户端是 dashscope，不是 OpenAI。
模型 qwen3-8b，训练方式 efficient_sft（LoRA），按训练 Token 计费。
不开混合数据。这一步只提交训练，不部署。

密钥只读环境变量 DASHSCOPE_API_KEY。

运行（会扣训练费，再跑一次会再提交一个任务）：
  conda activate ai_code
  python 第四章/finetune/run_finetune.py --submit
"""
import os
import sys
import time
from pathlib import Path

from dashscope import Client

# 训练集、验证集和脚本放在同一目录，不依赖当前工作目录。
HERE = Path(__file__).resolve().parent
TRAIN = HERE / "train.jsonl"
VALID = HERE / "valid.jsonl"
MODEL = "qwen3-8b"
# 这三种状态表示云端任务已经结束，本地不必再查。
TERMINAL = {"SUCCEEDED", "FAILED", "CANCELED"}


def redact(text):
    """报错文本里如果带了密钥，先换成 *** 再打印。"""
    key = os.environ.get("DASHSCOPE_API_KEY") or ""
    if key:
        text = text.replace(key, "***")
    return text


def show(job):
    """只打印任务号、状态和模型名，不打印完整响应。"""
    print(f"job_id={job.job_id}")
    print(f"status={job.status}")
    print(f"model={job.model}")
    print(f"training_type={job.training_type}")
    # SDK 把接口的 finetuned_output 收成 finetuned_model。
    # 任务刚创建时就会有这个名字，不代表训练已经成功。
    output = getattr(job, "finetuned_model", None)
    if output:
        print(f"finetuned_output={output}")
    message = getattr(job, "message", None)
    if message:
        print(f"message={redact(str(message))}")


def main():
    # 不带 --submit 就直接退出，避免误点再交一个计费任务。
    if "--submit" not in sys.argv:
        print("加上 --submit 才会上传 JSONL 并创建计费训练任务。")
        return
    if not os.environ.get("DASHSCOPE_API_KEY"):
        sys.exit("缺少环境变量 DASHSCOPE_API_KEY")

    # Client() 自己读 DASHSCOPE_API_KEY。没配业务空间时走北京的
    # https://dashscope.aliyuncs.com ，并打印一条 workspace 警告。
    client = Client()
    # purpose 只用于本地检查 JSONL。每行必须是一个 JSON 对象。
    train = client.files.upload(file_path=str(TRAIN), purpose="fine-tune")
    valid = client.files.upload(file_path=str(VALID), purpose="fine-tune")
    print(f"train_file_id={train.file_id}")
    print(f"valid_file_id={valid.file_id}")

    # mode 会写成请求体里的 training_type。
    # efficient_sft 是 LoRA：只训练新增的一小部分参数。
    # 通过这个接口创建的任务按 Token 计费，不能选按小时的训练单元。
    job = client.fine_tunes.create(
        model=MODEL,
        training_file_ids=train.file_id,
        validation_file_ids=valid.file_id,
        mode="efficient_sft",
        hyper_parameters={
            # 数据过 3 遍。费用按「Token 数 × 循环次数」算，遍数会直接乘进去。
            "n_epochs": 3,
            # 接口只接受 8–1024。验证集条数必须大于它，所以 valid.jsonl 要多于 8 条。
            # 批次大小不改变计费的 Token 总量。
            "batch_size": 8,
            # 单条超过这个长度会被丢掉。当前午餐样本都很短。
            "max_length": 8192,
            # 关掉混合训练，避免再混入百炼的通用语料并按那些 Token 计费。
            "data_augmentation": False,
            # LoRA 的秩。接口推荐 64，只影响改动幅度，不改变单价。
            "lora_rank": 64,
            # 文本模型也要带上。接口说明里，按 Token 计费需要 freeze_vit 为 true。
            "freeze_vit": True,
        },
    )
    show(job)

    # 最多查 4 次，大约 1 分钟。到点就退出，云上的训练继续。
    # 训练日志出现 Fine-tune succeeded 之后，任务状态仍可能是 RUNNING，
    # 要等平台登记完模型才会变成 SUCCEEDED。
    for _ in range(4):
        if job.status in TERMINAL:
            break
        time.sleep(15)
        job = client.fine_tunes.get(job.job_id)
        show(job)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(redact(f"{type(exc).__name__}: {exc}"))
