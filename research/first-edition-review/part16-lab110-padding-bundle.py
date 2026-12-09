"""Package one D02 batch and the post-step-four parameters, without external weights."""
from pathlib import Path
from part16_reader_archive import pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/"labs/110-diffusion-transformer"
CASES = HERE/"part16-lab110/d02-v1"
PUBLIC = ROOT/"docs/public/labs/dit-gradients"

GUIDE = """Lab110 · 为什么填了七个空位，梯度反而小了？

解压后在含 labs 和 research 的目录打开 PowerShell。若已完成第一份梯度实验，可使用原来的独立 Python 环境。若要新建，以下步骤适用于 Windows x86-64、CPython 3.12，参考运行使用 3.12.16。

$lab = 'labs/110-diffusion-transformer'
py -3.12 -m venv .venv
$python = '.venv/Scripts/python.exe'
& $python -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest wheels
& $python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging
& $python -m pip check

切到配套环境，用一个尚不存在的输出文件名执行下面的命令。

$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
& $python -B -X utf8 "$lab/d_padding.py" --out my-padding.json

先看 micro 为 24 的记录，随后看 micro 为 2 的记录。两种分法在相同的第四步参照参数上做第五批的反向传播，不进行第五次更新。24 个位置中，只有开头 17 个位置有效。correct 和 wrong 的分子完全相同，分母分别是 17 和 24。norm_ratio 是梯度范数与逐样本参照范数的比值，relative_l2 是差向量的范数除以参照范数。outside 数的是超过逐元素容差的坐标。changed_padding_same_gradient 记录了替换末尾七个输入及目标后，正确梯度是否逐元素未变。

两份 candidate-5.npz 对应两种分法。reference-4.npz 提供第四次更新后的参数，reference-5.npz 提供同一批输入、目标与逐样本梯度。本包只取 D64-L4-P2 的这四份原始数组，两个 manifest.json 保留原作业清单，其他文件可查完整仓库。输入使用同形的诊断潜数组，不含预训练模型，也不进行图片质量评价。

完整的 32 组对照结果见 research/first-edition-review/part16-lab110-padding.json。只有完整仓库才具备 --all 所需的其余模型数组。更换硬件或依赖可能改变末位，程序会明确报告保存梯度和重放梯度之间的差异。
"""

if __name__=="__main__":
    files = [ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",HERE/"part16-lab110-padding.json"]
    files += [LAB/n for n in ("b-layout-v1.json","b_models.py","b_inputs.py","b_probe.py","d_cpu_environment.py",
                              "d_padding.py","requirements-cpu-win-py312.txt","d_cpu_compare.py","d-plan-v1.json",
                              "d-profiles-v1.json")]
    for profile in ("full","accum"):
        folder = CASES/f"D02-D64-L4-P2--B-cpu-{profile}--fp32"
        files += [folder/n for n in ("manifest.json","candidate-5.npz","result.json","batch-5.json")]
        if profile=="full":
            files.extend([folder/"reference-4.npz",folder/"reference-5.npz"])
    pack("dit-padding",PUBLIC/"dit-padding.zip",files,GUIDE,HERE/"part16-lab110-padding-bundle.json")
