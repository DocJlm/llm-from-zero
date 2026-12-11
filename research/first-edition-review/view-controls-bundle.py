"""Downloadable supplemental exercises for the two card labs."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

NAME = "view-controls"


if __name__=="__main__":
    a = ROOT/"labs/194-card-points"
    b = ROOT/"labs/195-smolvlm-views"
    paths = [ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    paths.extend(a/k for k in ("move_point.py","score_cards.py","scene.json","cards.png","empty.png"))
    paths.extend(b/k for k in ("compare_views.py","inspect_views.py","pixels.json"))
    paths.extend(sorted((b/"images").glob("*.png")))
    paths.extend(ROOT/"research/reading"/k for k in (
        "smolvlm-cards-plan-20261210.json","smolvlm-cards-20261210.json",
        "smolvlm-cross-20261211-plan.json","smolvlm-cross-20261211.py","smolvlm-cross-20261211.json",
        "smolvlm-decode-20261211.json","molmo-pairing-20261211.json"))
    paths.append(ROOT/"research/manifests/part16-smolvlm-256m-instruct.json")
    start = """解压后从含 labs 和 research 的 view-controls 目录运行。使用 Python 3.10 或以上版本。

一、只用 CPU 和已保存的数据
python -m pip install Pillow numpy
python -B labs/194-card-points/move_point.py
python -B labs/195-smolvlm-views/compare_views.py

第一项改变第三个点的横坐标。先看 original 的 hits，再看 examples 中 percent 等于 7 时的 pairs 和 hits。by_hit_count 里命中一张、两张、三张的答卷数分别为 8、69、24。
第二项从四幅原图、十六幅处理后的图和已有记录重建输入。五组答案里每行从左到右依次为左下有卡、只留左上、左下移到右下、空桌面。核完应得到 recovered_tensors 为 80。空桌面的最后一幅视图在五组里完全相同。
这两条命令不加载模型。计分的点坐标是设定的。视觉回答来自固定模型的实际生成。

二、可选的二十次重新生成
从 https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct/tree/d039ab0d4b9311b617e8ffec1d06c8464364aeb3 取 research/manifests/part16-smolvlm-256m-instruct.json 列出的文件，保留文件名，放在同一 MODEL_DIR 目录。模型卡注明 Apache 2.0，权重不随包提供。另备 CPU 版 PyTorch 2.9.1、Transformers 4.57.3、NumPy、Pillow 和模型加载依赖。程序核对文件与版本，再以两个 CPU 线程、FP32 计算。此处的 MODEL_DIR 要改成实际目录，my-answers.json 须是新文件名。
python -B research/reading/smolvlm-cross-20261211.py --model-dir MODEL_DIR --out my-answers.json
python -B labs/195-smolvlm-views/compare_views.py --run my-answers.json

后一条命令严格核对本次教学用的五组输入与记录。若其他环境出现不同生成，保留原始 JSON，对照 baseline_conflicts、new_tokens 和 same_rows_as_frozen。空格处理见 research/reading/smolvlm-decode-20261211.json。本包的重复全景是有意构造的对照。
原始处理逻辑见 https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/idefics3/image_processing_idefics3.py
原始计分逻辑见 https://github.com/allenai/molmo/blob/793fa387edfd6fd0f5b21eb8e0a7620a1f3799e1/olmo/eval/evaluators.py#L418-L473
本包使用本书程序和原创卡片。许可和第三方说明在包根目录。
"""
    pack(NAME,ROOT/f"docs/public/labs/{NAME}/{NAME}.zip",paths,start,Path(__file__).with_suffix(".json"))
