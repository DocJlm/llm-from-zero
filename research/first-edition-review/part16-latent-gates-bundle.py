"""Pack the five native Lab109 construction gates and the nine existing arithmetic reports."""
import json
from pathlib import Path
from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/109-latent-image-generation"
GATES=HERE/"part16-latent-gates"
NAME="latent-construction"


if __name__=="__main__":
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    files += [LAB/n for n in ("a-evidence-v1.json","a_read_evidence.py","b_gate.py","b_models.py","b-plan-v1.json",
                              "b-design-v1.json","b-layout-v1.json","requirements-cpu-win-py312.txt")]
    index=json.loads((LAB/"a-evidence-v1.json").read_bytes())
    files += [ROOT/r["source"]["path"] for r in index["records"]]
    materials=LAB/"results/materials-first-v1"
    files += [p for p in materials.iterdir() if p.suffix in {".npy",".jsonl"} or p.name in {"report.json","scorer-contract.json","contact.png"}]
    files += [p for p in GATES.glob("G-*/*") if p.is_file()]
    files += [ROOT/"docs/public/labs/latent-construction/vq-codes.png"]
    start="""Lab109 · 从一张图追到一个码，再追到梯度

解压后，在可见 labs 与 research 的目录运行。先用任意适用的 Python 3 查看已有有限算术证据：
python -B -X utf8 labs/109-latent-image-generation/a_read_evidence.py
python -B -X utf8 labs/109-latent-image-generation/a_read_evidence.py --group evaluation --case 1
该入口核对九份原报告的身份与 121 个已保存检查，展开条件互换的反例。读取报告不会重跑数值试验。

G 层实际构造五个网络，对两张固定输入做前向与反向，写出状态再用另一个初始化种子构造的空模型加载，并比较输入不变时的输出。使用独立 CPython 3.12 CPU 环境。以下 Windows x64 锁包含 PyTorch 2.9.1+cpu、NumPy 1.26.4、Pillow 12.0.0 和需要的依赖，按发布方 SHA 核对后安装。
python -m pip download --no-deps --require-hashes -r labs/109-latent-image-generation/requirements-cpu-win-py312.txt --dest wheels
python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging
python -m pip check

python -B -X utf8 labs/109-latent-image-generation/b_gate.py --job G-VQ --wheels wheels --out my-vq
其他四条 --job 依次为 G-AE、G-KL、G-PIX-denoiser、G-LAT-denoiser，各用新的输出目录。其他系统需自行提供相同核心版本的本平台 CPU wheels，原始结果使用 CPython 3.12.16、单线程。

report.json 登记每个参数名、形状、参数和梯度的摘要与梯度范数。probe.npz 保存实际输入与输出，VQ 另外保存 indices、encoded、chosen、latent。model.pt 是初始权重。打开 docs/public/labs/latent-construction/vq-codes.png，对照训练集第 0 与第 215 行的两个 8×8 编号阵列。两张图用同一码本，编号 55 在各图都出现 26 次，全部 128 个位置命中 18 个不同的码。
此处没有执行优化器更新。首轮投影为零的去噪器可以有有限而数值为零的梯度。G 阶段回答网络是否按结构接好，重建能力、码本覆盖和条件生成质量还需要独立训练和评价。
"""
    pack(NAME,ROOT/"docs/public/labs"/NAME/(NAME+".zip"),files,start,HERE/"part16-latent-gates-bundle.json")
