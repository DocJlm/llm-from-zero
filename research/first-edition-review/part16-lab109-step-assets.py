"""Prepare the four fixed example images per condition and a portable paired-score exercise."""
from importlib import import_module
import json
from pathlib import Path

import numpy as np
from PIL import Image

from part16_reader_archive import pack

lesson = import_module("part16-lab109-sample-lesson")
study = import_module("part16-lab109-sample-steps")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REC = study.RECORD
PUBLIC = lesson.PUBLIC
START = """Lab109 · 同一个起点多走 48 步

解压后进入含 research 的目录。只需 Python 3.10 或更高版本即可从原始评分重算整张表。
python -B -X utf8 research/first-edition-review/part16-lab109-sample-steps.py --out my-steps.json

将 my-steps.json 与 research/first-edition-review/part16-conditional-diffusion/sample-steps.json 对照。
每条路线、引导和采样种子有一对作业。四个格子按 neither、gained、lost、both 表示两次均未通过、仅 64 步通过、仅 16 步通过、两次均通过。nearest_condition 只问唯一最近模板的三个属性，accepted 检查模板距离和唯一性，matched 要求模板接受且属性符合。

例如选 VQ、引导 1、采样种子 11。先在 transitions 中数这对作业的全部 3072 个起点，再在 conditions 中找红方形左上 c0s0p0 的 128 个起点。查看任一作业对应条件的 slots.jsonl，同一个 slot 的两行才是一对。每个作业的 report.json 另给出模式直方图、总变差距离和原分母。

factorial 给出同一路线、同一采样种子下的四格对照。顺序为强度 1 的 16/64 步、强度 3 的 16/64 步。对四个计数 a、b、c、d 计算 (d-c)-(b-a)，再除以 3072 即得比例尺度的差中之差。第 1704 节的例子选 VQ、种子 22，可从四份作业的原始行复算。deliberately_shifted_match_control 是故意配错行的教学对照，把每种条件的第 j 个短轨迹槽与第 (j+1) mod 128 个长轨迹槽比较。模型没有重新生成。

sample-galleries 下每份 npz 的 first_four 给出 24 个条件的前四张 FP32 图，轴依次是条件、样本、通道、高、宽。每个条件的 receipt.json 列有完整 128 张浮点输出和评分原件的 SHA256。

要重新生成图，在同一章节另下载“条件采样实验”基础包，按其 START.txt 安装锁定的 CPU 环境。保留两个解压目录各自的内容。从基础包根目录运行以下 PowerShell 命令。本例在新目录重做完整的 64 步 VQ 作业。
$lab = 'labs/109-latent-image-generation'
$review = 'research/first-edition-review'
$rec = "$review/part16-conditional-diffusion"
$first = "$review/part16-first-stage"
$job = 'S-VQ-101-n64-s1-r22'
python -B -X utf8 "$lab/b_conditional_sample.py" --job $job --diffusion $rec --first-stage $first --out "my-samples/$job"
python -B -X utf8 "$review/part16-lab109-sample-check.py" --job $job --diffusion $rec --first-stage $first --samples my-samples --out my-vq-check.json

把生成的各条件 receipt.json 与本配对包同名作业核对，可定位到评分或浮点图。只想做第一个条件可给采样命令加 --stop-after-conditions 1，并使用新输出目录。两个包共同提供完整采样程序、权重、原始模板、评分、可复核的运行记录。原始 32 组浮点输出另随本书仓库归档。
"""


def save_gallery(job, condition_ids, new_job):
    gallery = REC / "sample-galleries" / (job + ".npz")
    if not new_job:
        return gallery
    samples = []
    for cid in condition_ids:
        folder = REC / "samples" / job / cid
        with np.load(folder / "outputs.npz") as raw:
            four = raw["image"][:4].copy()
        assert four.dtype == np.float32 and four.shape == (4, 3, 32, 32)
        assert np.isfinite(four).all() and four.min() >= -1 and four.max() <= 1
        pixels = np.rint((four.astype(np.float64) / 2 + .5) * 255).astype(np.uint8)
        lesson.strip(pixels.transpose(0, 2, 3, 1), PUBLIC / (job + "-" + cid + ".png"))
        samples.append(four)
    np.savez_compressed(gallery, first_four=np.stack(samples))
    return gallery


def export():
    summary = study.study(REC)
    summary_file = REC / "sample-steps.json"
    summary_file.write_bytes((json.dumps(summary, indent=2) + "\n").encode())
    conditions = lesson.read(PUBLIC / "lesson.json")["conditions"]
    condition_ids = [item["id"] for item in conditions]
    files = [ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md", HERE / "part16-lab109-sample-steps.py", summary_file,
             REC / "step-example.npz", REC / "step-example.json", PUBLIC / "slot-2210.png"]
    for pair in summary["pairs"]:
        for index, job in enumerate(pair["jobs"]):
            new_job = index == 1 and (pair["guidance"], pair["sampling_seed"]) != (1, 11)
            gallery = save_gallery(job, condition_ids, new_job)
            folder = REC / "samples" / job
            files.extend([gallery, folder / "plan.json", folder / "report.json", REC / "sample-checks" / (job + ".json")])
            for cid in condition_ids:
                files.extend(folder / cid / name for name in ("slots.jsonl", "receipt.json"))
            with np.load(gallery) as source:
                values = source["first_four"]
                assert values.shape == (24, 4, 3, 32, 32)
                for i, cid in enumerate(condition_ids):
                    expected = np.rint((values[i].astype(np.float64) / 2 + .5) * 255).astype(np.uint8)
                    rgb = expected.transpose(2, 0, 3, 1).reshape(32, 128, 3)
                    with Image.open(PUBLIC / (job + "-" + cid + ".png")) as png:
                        assert png.mode == "RGB" and np.array_equal(np.asarray(png), rgb)
    public_file = PUBLIC / "steps.json"
    public_file.write_bytes((json.dumps(dict(conditions=conditions, pairs=summary["pairs"]), ensure_ascii=False,
                                        separators=(",", ":")) + "\n").encode())
    files.append(public_file)
    pack("ddim-step-pairs", PUBLIC / "ddim-step-pairs.zip", files, START, HERE / "part16-lab109-step-bundle.json")


if __name__ == "__main__":
    export()
