"""Build a seed-101 conditional DDIM reader archive from the registered weights and slot receipts."""
import hashlib
import json
from pathlib import Path
from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/109-latent-image-generation"
REC=HERE/"part16-conditional-diffusion"
FIRST=HERE/"part16-first-stage"
PUBLIC=ROOT/"docs/public/labs/conditional-ddim"
START="""Lab109 · 固定噪声、条件与采样评分

本包有 20 个训练后采样作业和 4 个未训练去噪器对照。四条路线均用训练种子 101。16 步时分别比较引导强度 1 与 3，两个采样种子各自做配对比较。64 步的训练后与初始模型对照使用引导强度 1、采样种子 11。每个作业 24 个条件，每条件 128 槽，各自有 3,072 行。

直接读数：在 research/first-edition-review/part16-conditional-diffusion/samples 中选择作业。report.json 列出每个条件的所有分母、目标模式计数、其他类别、覆盖和总变差距离。各条件文件夹的 slots.jsonl 保存 128 条原始评分；nearest 是最接近的模板，即使距离太远也会保存，matched 同时要求被接受并满足请求。sample-galleries 中的 first_four 是按条件顺序排列的未取整 FP32 输出，形状为 24×4×3×32×32。各作业第一批另存第 0 槽的反向轨迹和整批中点。全部槽的完整浮点图可用以下命令重算，仓库中的 outputs.npz 也分条件保存。

运行环境：Windows x64，基线为 CPython 3.12.16 和 CPU 版 Torch 2.9.1。以下 PowerShell 命令从解压后含 labs 和 research 的目录运行。依赖文件列出 wheel 的上游来源及 SHA。
$lab = 'labs/109-latent-image-generation'
$review = 'research/first-edition-review'
$rec = "$review/part16-conditional-diffusion"
$first = "$review/part16-first-stage"
python -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest wheels
python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging

先只跑第一种条件，共 128 个槽，再在新目录接续其余 23 种。采样器会先校验已保存的行号和文件。请保留两个命令中相同的作业名、权重、起点与运行环境。
$job = 'S-VQ-101-n16-s1-r11'
python -B -X utf8 "$lab/b_conditional_sample.py" --job $job --diffusion $rec --first-stage $first --stop-after-conditions 1 --out my-prefix
python -B -X utf8 "$lab/b_conditional_sample.py" --job $job --diffusion $rec --first-stage $first --resume-from my-prefix --out "my-samples/$job"
python -B -X utf8 "$review/part16-lab109-sample-check.py" --job $job --diffusion $rec --first-stage $first --samples my-samples --out my-vq-check.json
python -B -X utf8 "$lab/b_sample_controls.py" --diffusion $rec --first-stage $first --out my-template-controls.json

对比 report.json 与逐条件 receipt.json 中的 outputs.npz、slots.jsonl 和 trajectory.npz 校验值。换为 Z-VQ 可使用初始去噪器和同一训练过的 VQ 解码器。每次也可以直接选择新目录完整运行。原始采样程序和本批实际环境身份在 sample-source 中留存。现行入口为采样环境单独记账，并能验证已完成的同版本作业；以前生成的结果保留各自程序的真实校验值。
"""


def bundle():
    lesson=json.loads((PUBLIC/"lesson.json").read_bytes())
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",HERE/"part16-lab109-sample-check.py",LAB/"b_sample_controls.py",REC/"sample-controls.json",
           HERE/"part16-lab109-sample-overview.py",REC/"sample-summary.json",
           REC/"sample-source/b_conditional_sample.py",REC/"sample-source/runtime-check.json",PUBLIC/"lesson.json",PUBLIC/"slot-2054.png"]
    files.extend(LAB/n for n in ("b_models.py","b_materials.py","b_gate.py","b_first_train.py","b_conditional_sample.py",
                              "b-plan-v1.json","b-design-v1.json","requirements-cpu-win-py312.txt"))
    material=LAB/"results/materials-first-v1"
    files.extend(material/n for n in ("report.json","evaluation-library.npy","evaluation-library.jsonl","scorer-contract.json"))
    allowed={hashlib.sha256(p.read_bytes()).hexdigest() for p in (LAB/"b_conditional_sample.py",REC/"sample-source/b_conditional_sample.py")}
    evaluated=0
    for route,grid in lesson["routes"].items():
        train=REC/"train"/f"DT-{route}-101"
        files.extend(train/n for n in ("report.json","step-0000.pt","step-6000.pt"))
        files.append(REC/"evaluation"/f"DE-{route}-101/report.json")
        if route!="PIX":
            files.extend([FIRST/"train"/f"AT-{route}-101/step-3000.pt", FIRST/"evaluation"/f"X-{route}-101/report.json"])
        for config in grid.values():
            name=config["job"]
            output=REC/"samples"/name
            assert json.loads((output/"plan.json").read_bytes())["sources"]["b_conditional_sample.py"] in allowed
            files.extend([output/"plan.json",output/"report.json",output/"c0s0p0/trajectory.npz",
                          REC/"sample-checks"/(name+".json"),REC/"sample-galleries"/(name+".npz")])
            for c in lesson["conditions"]:
                files.extend(output/c["id"]/n for n in ("receipt.json","slots.jsonl"))
            evaluated+=1
    assert evaluated==24
    pack("conditional-ddim",PUBLIC/"conditional-ddim.zip",files,START,HERE/"part16-lab109-sample-bundle.json")


if __name__=="__main__":
    bundle()
