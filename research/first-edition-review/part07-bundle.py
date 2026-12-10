"""Package the original corpora, training programs and saved runs used in chapters 701–704."""
from pathlib import Path

from part16_reader_archive import ROOT, pack

HERE = Path(__file__).resolve().parent
NAME = "first-training"
START = """第七编 · 第一次训练语言模型
解压后在含 labs 的目录打开终端。先阅读 labs/30-first-lm-training/README.md，按其中与你的平台对应的步骤准备 Python 3.12 和 PyTorch 2.8 CPU 环境。阅读第 702 节的 JSON 和 CSV 记录只需 Python 标准库。

1. 运行第 701 节的 26 项自检，或直接打开 200 步归档的 evaluation.csv，按验证损失找出应该保留的权重。
python -X utf8 labs/30-first-lm-training/check_examples.py

2. 复核已经保存的两次训练。Lab30 复算所选权重和完整 77＋123 恢复；Lab32 复算两种历史长度的有效目标，再恢复长历史分支。命令会在临时目录做 CPU 运算。
python -X utf8 labs/30-first-lm-training/verify_saved_run.py
python -X utf8 labs/32-training-upgrade/verify_saved.py

3. 从头做自己的首次训练和上下文对照。将以下输出目录留给这次运行。
python -X utf8 labs/30-first-lm-training/train.py --output my-first-run
python -X utf8 labs/32-training-upgrade/training_upgrade.py --compare --output my-context-comparison

Lab30 将 24 篇笔记分作训练、验证、测试三组。Lab32 沿用原文，并把已经看过的后两组作为开发材料。两组实验各有自己的数据文件和 README。Lab30 的 20 步试跑另放在 pilot-20260920，正式课文取数见 formal-20260920。第 704 节提供单卡迁移设计，本包附 CPU 记录。
"""


def files():
    paths = [ROOT / name for name in ("LICENSE.md", "THIRD_PARTY_NOTICES.md", "labs/28-transformer-block/decoder.py")]
    for name, inputs in {
        "30-first-lm-training": ("data", "outputs/pilot-20260920", "outputs/formal-20260920"),
        "32-training-upgrade": ("configs", "data", "outputs/formal-20260920"),
    }.items():
        folder = ROOT / "labs" / name
        paths.extend(p for p in folder.iterdir() if p.is_file() and p.suffix in {".md", ".txt", ".py"})
        for relative in inputs:
            source = folder / relative
            assert source.is_dir()
            paths.extend(p for p in source.rglob("*") if p.is_file() and p.suffix in {".md", ".jsonl", ".json", ".csv", ".pt"})
    return paths


if __name__ == "__main__":
    pack(NAME, ROOT / "docs/public/labs" / NAME / (NAME + ".zip"), files(), START, HERE / "part07-bundle.json")
