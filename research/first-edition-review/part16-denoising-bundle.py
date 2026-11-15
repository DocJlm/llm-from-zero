"""Build one self-contained reader package per learned denoising task."""
from pathlib import Path

from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/108-image-diffusion"
REC=HERE/"part16-denoising-record"


def build(task):
    name={"B1":"denoising-points","B2":"denoising-stripes"}[task]
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",HERE/"part16-denoising-check.py",REC/"lesson.json"]
    files += [LAB/n for n in ("b_network.py","b_train.py","b_resume_probe.py","b_measure.py","b_materials.py","b_oracle.py",
                              "b-plan-v1.json","b-design-v1.json")]
    material=LAB/"results/b-materials-first-v1"
    files += [material/n for n in ("b-plan-v1.json","b-design-v1.json","parameter-layouts.json","schedule.json","report.json")]
    files += list(material.glob(task.lower()+"-*.npy"))
    files += list(material.glob(task.lower()+"-*-rows.jsonl"))
    for group in ("checks","train","outcomes"):
        for d in (REC/group).iterdir():
            if task not in d.name.split("-"):continue
            files += [p for p in d.rglob("*") if p.is_file()]
    if task=="B1":
        files+=list((HERE/"part16-diffusion-oracle").glob("*/report.json"))
    spec={"B1":"3,000","B2":"4,000"}[task]
    instructions=f"""Lab108 · {task} 学习去噪器

解压后，在同时含有 labs 与 research 的目录运行下列命令。下面以 CPU 为例，保存的实验使用 PyTorch 2.9.1、NumPy 2.3.5 和 Pillow。原始材料已经放入包内。运行训练前使用独立 Python 环境。
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install numpy==2.3.5 Pillow

先验证本包已有的训练、采样和逐例评测记录。它会重做全部生成结果分类，并从每份最终检查点对 dev/test 的每个时间重新算一个 64 行批次。
python -B -X utf8 research/first-edition-review/part16-denoising-check.py --task {task}

检查网络与第 7 步退出恢复。my-checks 下会留下整条训练、退出前 7 步、用新 Python 进程重载后的 13 步，以及只清空 Adam 时的第 8 步对照。
python -B -X utf8 labs/108-image-diffusion/b_resume_probe.py --task {task} --out my-checks

完整训练种子 101 共 {spec} 次更新，然后做固定噪声去噪评价以及三个采样器、两种采样种子的全部生成与初始模型参照。
python -B -X utf8 labs/108-image-diffusion/b_train.py --job B01-{task}-101 --checks my-checks --out my-train/B01-{task}-101
python -B -X utf8 labs/108-image-diffusion/b_measure.py --task {task} --seed 101 --groups B02 B03 B05 --train my-train --out my-outcomes

若想直接用包内最终检查点，最后一条的 --train 也可以指向 research/first-edition-review/part16-denoising-record/train。只看去噪误差则选 --groups B02。202、303 两个训练种子同样可运行 B01、B02、B03，B05 只为种子 101 注册。训练与按步采样的时间上限可用 --wall-seconds 调整。
在任意完整更新边界停下并重启，例如把训练命令加 --stop-at 7，恢复时删去 --stop-at 并加 --resume my-train/B01-{task}-101/step-0007.pt，--out 改成新的 B01-{task}-101 目录。检查点文件包含模型、EMA、Adam、计数及随机状态。

outcomes 下 B02 的 per-example.npz 保存每一行的坐标均方误差。B03/B05 的 samples.npz 保存全部最终浮点输出、有效标记与归属，first-64.png 只是前 64 槽的显示副本。每个作业的 report.json 记录父检查点身份和完整分母。B1 的解析采样另有独立下载包。
"""
    dest=ROOT/"docs/public/labs"/name/(name+".zip")
    pack(name,dest,files,instructions,HERE/("part16-"+name+"-bundle.json"))


if __name__=="__main__":
    for task in ("B1","B2"):
        build(task)
