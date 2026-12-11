"""Ship the local plan, selection and locator commands referenced by Labs 112–114."""
from hashlib import sha256
from pathlib import Path

from part16_reader_archive import ROOT, pack

HERE = Path(__file__).resolve().parent
NAME = "multimodal-plan-inputs"
PUBLIC = ROOT / "docs/public/labs" / NAME
ARCHIVE = PUBLIC / (NAME + ".zip")
MANIFEST = HERE / "selection-steps-archive.json"
GROUPS = {
    "labs/112-video-generation": [
        "c_job_plan_v1.py", "c_release_interfaces_v1.py", "C_EXPERIMENT_DESIGN_V1.md",
        "C_RELEASE_CONTRACT_V2.md", "C4_SAMPLER_RECHECK_V1.md",
        "results/c4-release-first-v1/report.json", "results/c4-sampler-recheck-v1/report.json",
    ],
    "labs/113-unified-multimodal": [
        "data_eval_v1.py", "probe_data_eval_v1.py", "DATA_AND_EVALUATION_V1.md",
        "b_job_plan_v1.py", "b_unified_experiment_v1.py", "b-experiment-v1.json",
        "b_select_complete_v1.py", "b_select_complete_v2.py", "check_selection_schedule.py", "B_SELECTION_ADDENDUM_V1.md", "c_plan_eval_v1.py",
        "c_runtime_v2.py", "c-release-v1.json", "c-environment-candidate-v1.txt",
        "results/data-v1/scenes.jsonl", "results/data-v1/requests.jsonl", "results/data-v1/manifest.json",
    ],
    "labs/114-multimodal-evidence": [
        "build_bundle_v1.py", "evidence_v1.py", "probe_locators_v1.py", "CONTRACT_V1.md",
    ],
    "labs/101-image-resolution/document-inputs-v1": ["P1.png", "P2.png", "origin.json"],
    "labs/104-audio-inputs/materials/reference-v1": ["low_then_high.wav", "high_then_low.wav", "manifest.json"],
}
GUIDE = """多模态实验的计划与定位

在能看到 START.txt 和 labs 的目录打开终端。每次写入结果时使用新目录。
下面的命令假定 python 指向已装好本节依赖的环境。Windows 下也可以用实验页上的环境解释器路径。

Lab112　做视频模型的比较之前，先列出哪些请求要用同一张图
安装 Pillow 12.0.0，运行
python -X utf8 labs/112-video-generation/c_job_plan_v1.py --output labs/112-video-generation/results/my-c-plan
打开 requests.jsonl 查看路线、输入图和随机种子。96 行都是计划，耗时、显存与生成视频要等模型实际运行后才能填写。

Lab113　先核对数据，再安排训练与评测
本节 CPU 环境使用 NumPy、Pillow 和 PyTorch。版本与安装命令在实验页的“为小模型准备独立CPU环境”一节。
python -X utf8 labs/113-unified-multimodal/probe_data_eval_v1.py --data labs/113-unified-multimodal/results/data-v1 --output labs/113-unified-multimodal/results/my-data-check
python -X utf8 labs/113-unified-multimodal/b_job_plan_v1.py --output labs/113-unified-multimodal/results/my-b-plan
python -X utf8 labs/113-unified-multimodal/c_plan_eval_v1.py plan --output labs/113-unified-multimodal/results/my-c-plan
先用十份构造的候选记录试试少一步、重复一步和打乱次序时，选择器会写出什么。
python -X utf8 labs/113-unified-multimodal/check_selection_schedule.py
正式比较时，把同一作业的十份验证结果交给 b_select_complete_v2.py。程序读取每份结果核实的步数，与计划逐项核对。
运行 c_runtime_v2.py 的模型检查和生成还需按 c-release-v1.json 准备固定的外部源码、权重及独立环境。下载本包即可运行上面的计划命令。

Lab114　用已知图块和音频片段检查坐标
安装 Pillow 12.0.0。先从两张表格图、两段高低音生成资产目录，再检查原图坐标与音频帧区间。
python -X utf8 labs/114-multimodal-evidence/build_bundle_v1.py --output labs/114-multimodal-evidence/results/bundle-v1
python -X utf8 labs/114-multimodal-evidence/probe_locators_v1.py --bundle labs/114-multimodal-evidence/results/bundle-v1 --output labs/114-multimodal-evidence/results/my-locator-check
图的来源记录在 document-inputs-v1/origin.json。高低音来自 Lab104 的原创信号，原实验的完整信号清单见 reference-v1/manifest.json。本包选用了其中两段。

项目许可见 LICENSE.md，来源与修改说明见 THIRD_PARTY_NOTICES.md。
"""


def build():
    paths = [ROOT / folder / name for folder, names in GROUPS.items() for name in names]
    paths.extend([ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md"])
    pack(NAME, ARCHIVE, paths, GUIDE, MANIFEST)
    (PUBLIC / "SHA256SUMS.txt").write_bytes((sha256(ARCHIVE.read_bytes()).hexdigest() + "  " + ARCHIVE.name + "\n").encode())


if __name__ == "__main__":
    build()
