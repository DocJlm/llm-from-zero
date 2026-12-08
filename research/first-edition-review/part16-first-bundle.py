"""Build a reader archive for the three seed-101 Lab109 first stages."""
import hashlib
import json
from pathlib import Path
from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REC=HERE/"part16-first-stage"
LAB=ROOT/"labs/109-latent-image-generation"
NAME="first-stage-reconstruction"


if __name__=="__main__":
    historical = REC / "training-source/b_first_train.py"
    original = historical.read_bytes()
    current = (LAB / "b_first_train.py").read_bytes()
    cli = b'if __name__=="__main__":'
    assert cli in current and current.partition(cli)[0] == original.partition(cli)[0]
    for route in ("AE", "KL", "VQ"):
        receipt = json.loads((REC / "train" / f"AT-{route}-101/report.json").read_bytes())
        assert receipt["binding"]["sources"]["b_first_train.py"] == hashlib.sha256(original).hexdigest()
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",HERE/"part16-first-check.py",
           HERE/"part16-first-figure.py",REC/"environment-restored.json",REC/"training-source/b_first_train.py",
           ROOT/"docs/public/labs/first-reconstruction/checkpoints.png"]
    files += [LAB/n for n in ("b_gate.py","b_models.py","b_materials.py","b_first_train.py","b_first_resume.py",
                              "b_first_measure.py","b-design-v1.json","b-inputs-v1.json","b-layout-v1.json",
                              "b-plan-v1.json","requirements-cpu-win-py312.txt")]
    materials=LAB/"results/materials-first-v1"
    files += [f for f in materials.iterdir() if f.suffix in {".npy",".jsonl"} or f.name in {"scorer-contract.json","report.json"}]
    for route in ("AE","KL","VQ"):
        files.append(REC/"gates"/("G-"+route)/"report.json")
        recovery=REC/"recovery"/("R-"+route)
        files += [recovery/"report.json",recovery/"continuous/trace.jsonl",recovery/"prefix/trace.jsonl",recovery/"resumed/trace.jsonl"]
        train=REC/"train"/f"AT-{route}-101"
        files += [train/n for n in ("report.json","plan.json","step-3000.pt","trace.jsonl")]
        files += list(train.glob("probe-*.npy"))
        for group in ("AR","X"):
            files.extend(p for p in (REC/"evaluation"/f"{group}-{route}-101").iterdir() if p.is_file())
    instructions="""Lab109 · 训练后的重建与潜缓存

三个模型都用种子 101 训练了 3,000 步。打开 research/first-edition-review/part16-first-stage/evaluation，在 AR 目录对照三个划分的逐图 JSON 与原始浮点数组，从 X 目录读取训练集 216 条的冻结潜表示。AR 的 MSE 在 0 到 1 的显示尺度上计算，前景包含五个细线像素。KL 的 mode 使用后验均值，draw0 至 draw3 分别保存独立的后验样本及其噪声，每张图四次误差的均值另存。全部模型的最终检查点随包提供。中间检查点可自行重建。

种子 101 实际训练时使用的程序原件在 research/first-edition-review/part16-first-stage/training-source。labs 下的训练入口收紧了可选作业名，避免把条件去噪的恢复实验传给第一阶段训练器。两份程序的训练与保存逻辑逐字相同。新做恢复与训练请配套使用自己新产生的构建和恢复记录。要接着旧的中间检查点训练，应在单独的解压副本中将原件放回 labs/109-latent-image-generation/b_first_train.py，并使用该检查点绑定的原构建记录。

复算使用 CPython 3.12 及固定 CPU wheel。下列命令在解压后含有 labs 和 research 的目录运行。Windows x64 读者可用已附的发行文件清单下载到 wheels，再安装到独立环境。
python -m pip download --no-deps --require-hashes -r labs/109-latent-image-generation/requirements-cpu-win-py312.txt --dest wheels
python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging

使用包内训练权重，重建三个划分的全部输入并写出冻结缓存。--route 分别选择 AE、KL 或 VQ。每个作业都写入新的子目录。
python -B -X utf8 labs/109-latent-image-generation/b_first_measure.py --route KL --seed 101 --groups AR X --train research/first-edition-review/part16-first-stage/train --out my-evaluation

要用本机环境从头重做一条训练路线，先做构建，再做连续 20 步和断点 7+13 步。先创建 my-gates 目录。
python -c "from pathlib import Path; Path('my-gates').mkdir(exist_ok=True)"
python -B -X utf8 labs/109-latent-image-generation/b_gate.py --job G-KL --wheels wheels --out my-gates/G-KL
python -B -X utf8 labs/109-latent-image-generation/b_first_resume.py --route KL --gates my-gates --out my-recovery/R-KL
python -B -X utf8 labs/109-latent-image-generation/b_first_train.py --job AT-KL-101 --gates my-gates --recovery my-recovery --out my-train/AT-KL-101
换路线时请同步替换所有目录与作业名中的 KL。训练到第 0、300、1500、3000 步会保存状态。若需中断，可加 --stop-at 300，恢复时在新的输出目录使用 --resume 指向已有的 step-0300.pt。默认每次运行墙钟上限 3600 秒，到达时保存一个完整更新边界。
独立检查入口会从包内最终权重复算每格前 32 张，并对全部重建复核模板、细线与评分。
python -B -X utf8 research/first-edition-review/part16-first-check.py --out my-recheck.json
"""
    pack(NAME,ROOT/"docs/public/labs"/NAME/(NAME+".zip"),files,instructions,HERE/"part16-first-bundle.json")
