"""Pack the book's two original fixtures and an independent arithmetic walkthrough."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__ == "__main__":
    low = ROOT/"labs/53-low-rank-adaptation"
    sft = ROOT/"labs/54-small-sft"
    files = [low/name for name in ["verify_boundaries.py", "fixture.json", "adaptation.py",
                                    "quantization.py", "scalar_oracle.py"]]
    files += [sft/name for name in ["protocol.py", "data/dialogues.json", "vocabulary.json", "requirements.txt"]]
    files += [ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md"]
    guide = """解压后在含 labs 的目录打开终端。Python 3.10 及以上版本，默认只用标准库，整个实验不需要网络。

python labs/53-low-rank-adaptation/verify_boundaries.py
python labs/53-low-rank-adaptation/verify_boundaries.py --width 3 --scale 2

--width 从 1 到 5，控制把提示 1、2 和回答 3、结束标记 4 放进几格。
对照 sequence 的 before 和 after，找出 scored 中每个分数行与目标编号。再对照 no_prompt 和 with_prompt。
--scale 从 0、1、2 中选择。对照 adapter 的 base、separate、restored 与 duplicated。
scale 为 0 时，即使把适配增量多加了一次，结果也不变。要检查加载错误，请改用非零增量。

可选的原实验对照需要已装 PyTorch 的 CPU 环境。两份原实验的依赖记录见 labs/54-small-sft/requirements.txt。
python labs/53-low-rank-adaptation/verify_boundaries.py --labs

查看 fixtures 中的两层输出误差、重复加载的拒绝记录与训练集单轮和双轮对话的目标数。
只读本书原有数值与数据，不下载模型或启动训练。完整实验及其他运行方式见第十编。
"""
    pack("shift-reload", ROOT/"docs/public/labs/shift-reload/shift-reload.zip", files, guide, Path(__file__).with_suffix(".json"))
