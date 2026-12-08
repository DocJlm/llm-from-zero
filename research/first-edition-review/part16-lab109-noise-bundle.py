"""Bundle four seed-101 final denoisers and per-image eight-time metrics for local inference."""
from pathlib import Path
from part16_reader_archive import pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/109-latent-image-generation"
REC = HERE / "part16-conditional-diffusion"
FIRST = HERE / "part16-first-stage"
NAME = "denoising-diagnostics"
START = """Lab109 · 在八个噪声水平比较原始模型与滑动平均模型

先在 research/first-edition-review/part16-conditional-diffusion/evaluation 选择一个 DE 目录。每个 report.json 的 results 分 train、dev 和 combination_holdout。dev 是 72 张已见条件下留出的变体。combination_holdout 是六种未参与训练的属性组合，共 96 张。
by_time 的键是数学时间 t，从 1 开始。scores 中 zero 是始终预测零，raw_given 和 raw_null 分别是原始模型有条件和空条件的预测，ema_given 和 ema_null 对应滑动平均模型。每格的 squared_error_sum 除以 coordinates 得到 mse。per_image_mse 的行号对应同一划分 ids 的行号；mean_over_eight_times 将八个时间的 mse 各计一次。

不用训练框架也可以先用标准 Python 查一格。下列 PowerShell 命令在解压后的目录运行：
python -c "import json,pathlib; p=pathlib.Path('research/first-edition-review/part16-conditional-diffusion/evaluation/DE-KL-101/report.json'); r=json.loads(p.read_bytes())['results']['dev']['by_time']['64']['scores']; print([(k,v['mse'],v['coordinates']) for k,v in r.items()])"

要从权重做完整复算，使用与实验记录匹配的 Windows x64 CPU 环境。实验用 CPython 3.12.16、Torch 2.9.1+cpu。每条训练路线的最终检查点包含原始模型、EMA 和 Adam；三条潜路线还需要同种子的第一阶段最终权重与训练缓存。包中提供这些文件和原始构建记录。下面先以 KL 为例；将两个命令中的 KL 同时换成 PIX、AE 或 VQ 即可复算其他路线。每次选择新的输出目录。
$lab = 'labs/109-latent-image-generation'
$rec = 'research/first-edition-review/part16-conditional-diffusion'
$first = 'research/first-edition-review/part16-first-stage'
python -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest wheels
python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging
python -B -X utf8 "$lab/b_denoising_measure.py" --job DE-KL-101 --train "$rec/train" --gates "$rec/gates" --first-stage $first --out my-evaluation/DE-KL-101
python -B -X utf8 research/first-edition-review/part16-lab109-noise-check.py --route KL --record $rec --evaluation my-evaluation --first-stage $first --out my-KL-check.json

另外一条对照专看 KL 的开发集。在上面重算出的同一份噪声上，直接将含噪输入作为预测，可核对正文的 0.00000174。
python -B -X utf8 "$lab/b_noise_input_baseline.py" --evaluation my-evaluation/DE-KL-101 --first-stage $first --out my-copy-input.json

每次 DE 复算写出 24 份 npz，包含噪声、各条件预测和 KL 路线的后验噪声。可按原始报告的 array_sha256 核对文件身份。每条路线实际训练 6,000 步，诊断读取各自最终检查点，不需要重新训练。各路线的输出维数和所加噪声不同，八点误差衡量各自的噪声预测；从噪声生成整张图还需要运行反向采样与图像评价。
"""


def bundle():
    files = [ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md", HERE / "part16-lab109-noise-check.py",
             LAB / "b_noise_input_baseline.py", REC / "kl-dev-copy-input.json"]
    files += [LAB / n for n in ("b_gate.py","b_models.py","b_first_train.py","b_diffusion_train.py","b_denoising_measure.py",
              "requirements-cpu-win-py312.txt","b-design-v1.json","b-layout-v1.json","b-plan-v1.json")]
    material = LAB / "results/materials-first-v1"
    files.append(material / "report.json")
    for split in ("train","dev","combination_holdout"):
        files.extend(material/(split+ext) for ext in (".npy",".jsonl"))
        files.append(ROOT/"docs/public/labs"/NAME/(split+".png"))
    for kind in ("PIX","LAT"):
        files.append(REC/"gates"/f"G-{kind}-denoiser/report.json")
    for route in ("PIX","AE","KL","VQ"):
        train = REC / "train" / f"DT-{route}-101"
        files += [train/n for n in ("report.json","trace.jsonl","step-6000.pt")]
        de = REC / "evaluation" / f"DE-{route}-101"
        files += [de/n for n in ("report.json","recheck.json")]
        if route != "PIX":
            at = FIRST / "train" / f"AT-{route}-101"
            files += [at/n for n in ("report.json","step-3000.pt")]
            cache = FIRST / "evaluation" / f"X-{route}-101"
            files += [cache/n for n in ("report.json","latents.npz","rows.json")]
    pack(NAME,ROOT/"docs/public/labs"/NAME/(NAME+".zip"),files,START,HERE/"part16-lab109-noise-bundle.json")


if __name__ == "__main__":
    bundle()
