"""Make the three-run score tables and supplemental KL comparison reproducible offline."""
from importlib import import_module
import json
from pathlib import Path
import shutil

from part16_reader_archive import pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/109-latent-image-generation"
FIRST = HERE / "part16-first-stage"
REC = HERE / "part16-conditional-diffusion"
REPEATS = LAB / "results/b-training-repeats-v1"
START = """Lab109 · 三次独立训练与九格交叉对照

第一步，先从每张图的评分复算两张表。解压后在含 research 与 labs 的目录打开 PowerShell。下面两条命令只用 Python 标准库，参考环境为 Python 3.12。

python -B -X utf8 research/first-edition-review/part16-first-statistics.py --out my-reconstructions.json
python -B -X utf8 research/first-edition-review/part16-denoising-statistics.py --out my-denoising.json

将第一份输出与 labs/109-latent-image-generation/results/b-training-repeats-v1/summary.json 比较。依次找 results、AE、train、mode、accepted，values 顺序为三个训练种子 101、202、303。普通 AE 的三个值为 216、0、216。KL 的 mode 取后验均值，draw0 到 draw3 是四次抽样。posterior_four_draws 的连续误差先在同一张图内平均，各次的模板判定则都计入分母。

第二份对应 docs/public/labs/training-repeats/denoising.json。以 results、KL、dev、64 为例，ema_gain 是空条件误差减去有条件误差，ema_wins 在同图、同噪声下逐张数正差值。mean 这组先按每张图对八个时间求均值，再数正差值。values 中的三个数来自三次训练和各自登记的评估随机数。sample_sd 以训练重复为单位，分母为 3−1。

第二步，用三套 KL 权重重做第 64 步开发集的九格对照。包中保留原检查点、72 张原图、三份原始评估数组及交叉预测。在 Windows x64 的全新 CPython 3.12 虚拟环境里，按锁定的来源和哈希准备 CPU 依赖。已有同版依赖可直接进行最后一条命令。

$lab = 'labs/109-latent-image-generation'
python -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest wheels
python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging
python -B -X utf8 research/first-edition-review/part16-kl-diagnostic-grid.py --out my-grid

每行输出依次为训练种子、评估随机数组编号、有条件和空条件的 EMA 均方误差。my-grid 是新建的结果目录，复跑时请使用新的目录名。对照 research/first-edition-review/part16-conditional-diffusion/kl-dev64-grid 中的 grid.json 和 predictions.npz。对角线逐坐标核对原有预测，另外六格固定一套权重更换随机数组。相同列共用加噪与后验两份标准正态数组，各行由自己的编码器和缩放系数产生潜输入。

第三步，回到标准库环境。按请求分别清点三条潜空间路线的 72 个训练后采样作业。完成解压后执行下面一行。

python -B -X utf8 research/first-edition-review/part16-generation-statistics.py --routes AE KL VQ --out my-generation

打开 my-generation/by-condition.csv，筛选 route 为 VQ、steps 为 16、cfg_scale 为 1、scope 为 all、measure 为 matched。三行分别给出采样种子 11、22 与差值。再把 scope 改为 c1s0p2 和 c1s0p3，找出哪次训练在哪一个位置成功。coverage 和 tv 只对具体的请求条件计算。参考统计在 research/first-edition-review/part16-conditional-diffusion/latent-repeats 下。

同目录的上一级有 sample-contacts 文件夹。每张图按红、绿、蓝从左到右分三组，每组四格。上四行是方形，下四行是圆形，各按左上、右上、左下、右下排列。每种请求只展示从 0 开始的前四格。打开 samples 下同名文件夹的 c1s0p3/slots.jsonl，可查右下绿方形的全部 128 条记录。原始槽号等于条件序号乘 128 加组内序号，二者都从 0 开始。

这三次复算使用已存评分，采样侧只含 AE、KL、VQ，未纳入像素路线和初始网络。包内实际重做的模型推理仅限 KL 开发集第 64 步的两种 EMA 预测。所有训练和生成的浮点原件可查本书仓库。
"""


def bundle():
    public = ROOT / "docs/public/labs/training-repeats"
    public.mkdir(parents=True, exist_ok=True)
    summary = import_module("part16-denoising-statistics").summarize(REC)
    assert summary["error_count"] == 184320
    output = public / "denoising.json"
    output.write_bytes((json.dumps(summary, indent=2, allow_nan=False) + "\n").encode())
    shutil.copyfile(REPEATS / "ae-training-errors.png", public / "ae-training-errors.png")
    files = [ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md", output, public / "ae-training-errors.png",
             HERE / "part16-first-statistics.py", HERE / "part16-denoising-statistics.py",
             HERE / "part16-kl-diagnostic-grid.py", REPEATS / "summary.json"]
    files.extend(LAB / name for name in ("b_gate.py","b_models.py","b_first_train.py","b_diffusion_train.py",
                                        "b_denoising_measure.py","b-design-v1.json","requirements-cpu-win-py312.txt"))
    files.extend(LAB / "results/materials-first-v1" / name for name in ("dev.npy","dev.jsonl","report.json"))
    files.extend(REC / "kl-dev64-grid" / name for name in ("grid.json","predictions.npz"))
    files.extend([HERE / "part16-generation-statistics.py", LAB / "b-plan-v1.json",
                  LAB / "results/materials-first-v1/evaluation-library.jsonl",
                  LAB / "results/materials-first-v1/scorer-contract.json",
                  REC / "latent-repeats/summary.json", REC / "latent-repeats/by-condition.csv"])
    generation = json.loads((REC / "latent-repeats/summary.json").read_bytes())
    assert len(generation["per_job"]) == 72 and generation["totals"]["completed"] == 221184
    for job in generation["per_job"]:
        folder = REC / "samples" / job
        files.extend([REC / "sample-checks" / (job+".json"), REC / "sample-contacts" / (job+".png"),
                      folder / "plan.json", folder / "report.json"])
        for cid in generation["condition_support"]:
            files.extend([folder / cid / "receipt.json", folder / cid / "slots.jsonl"])
    for seed in summary["seeds"]:
        files.append(FIRST / ("independent.json" if seed == 101 else f"independent-{seed}.json"))
        for route in ("AE","KL","VQ"):
            files.append(FIRST / "train" / f"AT-{route}-{seed}" / "report.json")
            folder = FIRST / "evaluation" / f"AR-{route}-{seed}"
            files.append(folder / "report.json")
            for split in summary["splits"]:
                files.append(folder / f"{split}-mode.json")
                if route == "KL":
                    files.extend(folder / f"{split}-draw{k}.json" for k in range(4))
                    files.append(folder / f"{split}-posterior-mean-errors.json")
        for route in ("PIX","AE","KL","VQ"):
            files.append(REC / "train" / f"DT-{route}-{seed}" / "report.json")
            folder = REC / "evaluation" / f"DE-{route}-{seed}"
            files.extend(folder / name for name in ("report.json","recheck.json"))
        files.extend([FIRST / "train" / f"AT-KL-{seed}" / "step-3000.pt",
                      REC / "train" / f"DT-KL-{seed}" / "step-6000.pt",
                      REC / "evaluation" / f"DE-KL-{seed}" / "dev-t064.npz"])
    pack("training-repeats", public / "training-repeats.zip", files, START, HERE / "part16-repeats-bundle.json")


if __name__ == "__main__":
    bundle()
