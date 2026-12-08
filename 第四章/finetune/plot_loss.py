"""书中第 4 章：画出训练损失和验证损失。

书上从微调任务的 result_files 读 CSV。百炼没有这个文件，
同一次任务的损失在 fine_tunes.logs 的文本里，每行一个字典。
提供了验证集时才会有 eval_loss。这里用已经成功的任务
ft-202612081055-2373。中间没有验证损失的步，按书上的做法做线性插值。

运行：
  conda activate ai_code
  python 第四章/finetune/plot_loss.py
"""
import ast
import os
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from dashscope import Client

HERE = Path(__file__).resolve().parent
JOB_ID = "ft-202612081055-2373"


def losses_from_logs(content):
    """从日志里取出每一步的训练损失和验证损失。"""
    train = {}
    valid = {}
    for line in content.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        row = ast.literal_eval(line)
        step = row.get("step")
        if step is None:
            continue
        # 收尾那行的 train_loss 是全程平均，不是这一步的损失。
        if "loss" in row:
            train[step] = row["loss"]
        if "eval_loss" in row:
            valid[step] = row["eval_loss"]
    steps = sorted(set(train) | set(valid))
    return pd.DataFrame(
        {
            "step": steps,
            "train_loss": [train.get(step) for step in steps],
            "valid_loss": [valid.get(step) for step in steps],
        }
    )


def main():
    if not os.environ.get("DASHSCOPE_API_KEY"):
        sys.exit("缺少环境变量 DASHSCOPE_API_KEY。先 source ~/.zshrc")

    logs = Client().fine_tunes.logs(JOB_ID)
    df = losses_from_logs(logs.content or "")
    if df.empty:
        sys.exit(f"任务 {JOB_ID} 的日志里没有损失")

    # 验证损失只在部分步上有值，空档按书上的写法补成一条连续曲线。
    df["valid_loss_interpolated"] = df["valid_loss"].interpolate()
    print(df.to_string(index=False))

    plt.figure(figsize=(10, 6))
    plt.plot(df["step"], df["train_loss"], label="Train Loss", marker="o")
    plt.plot(
        df["step"],
        df["valid_loss_interpolated"],
        label="Valid Loss",
        marker="o",
        markersize=2,
    )
    plt.xlabel("Step")
    plt.ylabel("Loss")
    plt.title("Training and Validation Loss per Step")
    plt.legend()
    plt.grid(True)
    figure_path = HERE / "loss.png"
    plt.savefig(figure_path, bbox_inches="tight")
    print(f"损失图: {figure_path}")
    plt.show()


if __name__ == "__main__":
    main()
