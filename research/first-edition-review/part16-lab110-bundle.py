"""Export original templates, the historical A evidence, and the Lab110 B gradient probes."""
import json
from pathlib import Path
import shutil
from part16_reader_archive import pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/"labs/110-diffusion-transformer"
SAVED = HERE/"part16-lab110/probe-v1"
PUBLIC = ROOT/"docs/public/labs/dit-gradients"

GUIDE = """Lab110 · 哪一层先收到梯度

解压后在包含 labs 和 research 的目录打开 PowerShell。目录名尽量短。下文把根目录中的路径存为 $lab。

$lab = 'labs/110-diffusion-transformer'

一、先用标准库读已有的证据。Python 3.12 即可。

python -B -X utf8 "$lab/a_read_evidence.py" --group foundations --case 1
python -B -X utf8 "$lab/a_read_evidence.py" --group components
python -B -X utf8 "$lab/b_verify_probe.py"

第一条把四个小方块展开。第二条如实列出先前 FP64 尝试的失败，保留当时已经完成的十项。第三条校验 B 的来源和结果文件，按参数名称重数非零梯度。这里没有运行模型。

二、重做 16 套网络检查和四组对照。以下锁文件只适用于 Windows x86-64、CPython 3.12。参考运行使用 3.12.16。先建立独立环境。下载 13 个指定 wheel 需要网络，包内不含第三方依赖安装文件。已有相同文件时可直接用自己的 wheels 目录。

py -3.12 -m venv .venv
$python = '.venv/Scripts/python.exe'
& $python -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest wheels
& $python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging
& $python -m pip check

$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
& $python -B -X utf8 "$lab/b_probe.py" --wheels wheels --out my-probe
& $python -B -X utf8 "$lab/b_verify_probe.py" --report my-probe

重复时请换一个新输出目录。打开 my-probe/gradients.json，找到 seed 为 101、model 为 D64-L4-P2 的三次反向记录。第一轮 nonzero_names 只有 final.head 的 weight 与 bias。第二轮检查 attn_gate 和 qkv。第三轮再看这两个数。换成 D64-L4-P2-random-head 时，哪一项提前出现？最后比较两个随机化选项都打开的情况。

三、怎样核查读数

原件保存在 research/first-edition-review/part16-lab110/probe-v1。layouts.json 对应每个网络在种子 101 下的一次前后向，变量按完整名称记录。controls.json 可查四通道引导、裁剪和错误输入。gradients.json 的梯度范数在裁剪前计算，attn_gate 和 mlp_gate 仅指第一块调制权重的两段行。每组 3 次反向，前两次后各更新一次。三种子、四设置共进行 24 次独立诊断更新。输入为程序构造的 2×4×8×8 潜数组加固定噪声，并非受训编码器产生的缓存。不同处理器及软件组合可能出现数值差异。

这份包可复查 A 的五份旧报告、B 的网络构造和梯度传播。A_GUIDE_V1.md 与 B/C/D 的规格保留各自编写时的范围。B 的 419 项正式作业在此实验中执行了 0 项，没有评测生成质量。C 和 D 的规格、来源与许可供查阅，不含上游源码快照、预训练权重或外部数据集。
"""


def make():
    PUBLIC.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(SAVED/"gradients.json",PUBLIC/"gradients.json")
    files = [ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md"]
    files += [LAB/name for name in ("a-evidence-v1.json","a_read_evidence.py","a_foundations.py",
              "b_probe.py","b_verify_probe.py","b_models.py","b_inputs.py","b_design.py","b_materials.py",
              "b_contract.py","requirements-cpu-win-py312.txt")]
    files.extend(p for p in LAB.glob("*.md") if p.name!="README.md")
    for pattern in ("b-*.json","c-*.json","d-*.json","licenses/*.txt","results/materials-first-v1/*"):
        files.extend(LAB.glob(pattern))
    files.extend(SAVED.glob("*.json"))
    files.extend(ROOT/r["source"]["path"] for r in json.loads((LAB/"a-evidence-v1.json").read_bytes())["records"])
    files += [ROOT/"research/reading"/name for name in ("multimodal-dit-c-sources-v1.md",
              "multimodal-dit-c-sources-ledger-v1.json","multimodal-imagenet-classmap-errata-v1.md")]
    files.append(ROOT/"research/manifests/multimodal-dit-c-labels-v1.json")
    assert all(p.is_file() and p.is_relative_to(ROOT) for p in files)
    pack("dit-gradients",PUBLIC/"dit-gradients.zip",sorted(set(files)),GUIDE,HERE/"part16-lab110-bundle.json")


if __name__=="__main__":
    make()
