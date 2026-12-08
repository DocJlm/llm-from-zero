"""Publish the fixed input and recovery evidence for the four Lab109 diffusion routes."""
from pathlib import Path
from part16_reader_archive import pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/109-latent-image-generation"
DIFF = HERE / "part16-conditional-diffusion"
FIRST = HERE / "part16-first-stage"
NAME = "conditional-denoiser-recovery"

START = """Lab109 · 从第 7 步接着训练去噪器

先读 research/first-edition-review/part16-conditional-diffusion/recovery 下四条路线的 report.json。PIX 直接给彩色像素加噪；AE 和 VQ 给连续编码加噪；KL 每次先用缓存的均值、对数方差和新抽的后验噪声构造编码。四条路线均使用种子 101。

在每条路线的 ema-step8.npz 中，raw、ema、reset_ema 是同一对探针的噪声预测。后两份使用相同的第 8 步原始权重，分别从第 7 步的历史 EMA、从第 7 步原始权重更新。time 是从 0 开始的时间索引，drop 表示是否将三个属性同时置空。将每个数组的 [0,0,0,0] 取出，就能重算正文的像素示例。最大绝对变化用 abs(ema.astype(float64)-reset_ema.astype(float64)).max() 计算。

安装与运行
以下 PowerShell 命令从包含 labs 与 research 的解压目录执行。固定配方使用 Windows x64、CPython 3.12 和 CPU wheel。已记录运行环境为 CPython 3.12.16、Torch 2.9.1+cpu。先在独立环境中下载并核对已附哈希的 wheel，再从本地安装。
$lab = 'labs/109-latent-image-generation'
$records = 'research/first-edition-review/part16-conditional-diffusion'
$first = 'research/first-edition-review/part16-first-stage'
python -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest wheels
python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging

从零重跑连续和分段两条轨迹。先在自己的环境构建网络，潜路线共用 LAT 构建记录。下例先选 KL，将最后一条命令的 KL 和输出目录换成 AE、VQ 或 PIX 即可验证其他路线。每次给一个新的输出目录。
New-Item -ItemType Directory my-gates
python -B -X utf8 "$lab/b_gate.py" --job G-LAT-denoiser --wheels wheels --out my-gates/G-LAT-denoiser
python -B -X utf8 "$lab/b_gate.py" --job G-PIX-denoiser --wheels wheels --out my-gates/G-PIX-denoiser
python -B -X utf8 "$lab/b_diffusion_resume.py" --route KL --gates my-gates --first-stage $first --out my-runs/R-KL-diff

若使用与原实验匹配的环境，可以直接从包内的第 7 步继续。下面只执行第 8 步，可以把新的 trace.jsonl 和包内 resumed/trace.jsonl 的第一行逐字段比较。
python -B -X utf8 "$lab/b_diffusion_train.py" --job R-KL-diff --gates "$records/gates" --first-stage $first --resume "$records/recovery/R-KL-diff/prefix/step-0007.pt" --stop-at 8 --out my-step8

包内保留四条路线的第 7 步完整状态、原始两输入探针、逐步日志与小图形训练材料，并附三份冻结的第一阶段最终权重及其训练侧缓存。其他去噪检查点可由上面的 20 与 7+13 步实验重建。恢复实验每路线实际更新 40 次；生成质量另行评价。
"""


def bundle():
    files = [ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md", DIFF / "input-check.json"]
    files += [LAB / name for name in ("b_gate.py", "b_models.py", "b_first_train.py", "b_first_resume.py",
              "b_diffusion_train.py", "b_diffusion_resume.py", "b-design-v1.json", "b-plan-v1.json",
              "b-layout-v1.json", "requirements-cpu-win-py312.txt")]
    files += [LAB / "results/materials-first-v1" / name for name in ("report.json", "train.npy", "train.jsonl")]
    for kind in ("PIX", "LAT"):
        files += [DIFF / "gates" / f"G-{kind}-denoiser" / name for name in ("report.json", "probe.npz")]
    for route in ("PIX", "AE", "KL", "VQ"):
        folder = DIFF / "recovery" / f"R-{route}-diff"
        files += [folder / n for n in ("report.json", "ema-step8.npz", "prefix/step-0007.pt")]
        for leg in ("continuous", "prefix", "resumed"):
            files += [folder / leg / n for n in ("trace.jsonl", "report.json")]
            files.extend((folder / leg).glob("probe-*.npy"))
        if route != "PIX":
            train = FIRST / "train" / f"AT-{route}-101"
            files += [train / "report.json", train / "step-3000.pt"]
            cache = FIRST / "evaluation" / f"X-{route}-101"
            files += [cache / n for n in ("report.json", "latents.npz", "rows.json")]
    pack(NAME, ROOT / "docs/public/labs" / NAME / (NAME + ".zip"), files, START, HERE / "part16-denoiser-bundle.json")


if __name__ == "__main__":
    bundle()
