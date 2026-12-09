"""Offline D03 lesson for one CPU accumulation profile. Do not include third-party model data."""
from pathlib import Path
import shutil
from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/110-diffusion-transformer"
FIXTURE=HERE/"part16-lab110/d03-v2/D03-D64-L4-P2--B-cpu-accum--fp32"
PUBLIC=ROOT/"docs/public/labs/dit-resume"
GUIDE="""Lab110 · 断点之后，先比较哪一步？

解压后进入同时含有 labs 和 research 的目录。下面使用 PowerShell。先不安装任何依赖，直接用 Python 3.12 阅读原始证据。

$lab = 'labs/110-diffusion-transformer'
python -B -X utf8 "$lab/d_read_traces.py" --step 8
python -B -X utf8 "$lab/d_read_traces.py" --step 9

每次先核对连续 20 步与分段 7 加 13 步的原始记录。comparisons 中的 different 列出与完整恢复相比不同的字段。restore 表示完整恢复，fresh_adam 表示只丢掉 Adam 的两矩和步号，fresh_noise 表示只把加噪用的专用生成器退回初始种子，reset_ema 表示用第 7 步的原始权重覆盖当时的 EMA。先看第 8 步的 loss，再比更新后的 weights 和 ema。预期只丢 Adam 时 loss 相同而 weights 不同。接着查第 9 步的 loss。

复跑计算需要单进程 CPU 环境。参考版本是 Windows x86-64 上的 CPython 3.12.16。已完成前两份实验的读者可复用对应环境。没有环境时先按以下步骤建立，下载软件依赖需要联网。

py -3.12 -m venv .venv
$python = '.venv/Scripts/python.exe'
& $python -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest wheels
& $python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 packaging
& $python -m pip check

仅使用本书随包提供的自有教学模型检查点。在相同软件环境下，用新文件名重做以下对照。

$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
& $python -B -X utf8 "$lab/d_resume_lesson.py" --out my-replay.json

第 7 次更新结束时已经用完 168 个样本位置。四条轨迹各从同一个第 7 步检查点再走 13 步，合计 52 次教学更新。exact_replay_steps 列出与随包连续运行中损失、裁剪前梯度、原始权重、Adam 和 EMA 摘要均相同的步号。相同环境下预期为 8 到 20。不同设备和软件组合可能改变浮点结果。divergence 的步号按本次完整恢复对照计算，null 表示直到第 20 步仍一致。第 8 步的 EMA 一栏比较的是该次更新后的状态。

样本 ID 确定四个请求条件。这里的潜输入按坐标和更新号生成，训练集图像只用于材料核对，没有用受训编码器或生成质量指标。未执行 GPU、混合精度或跨进程数迁移。归档含一次完整 D03 的日志和检查点，实际复算入口只重放第 8 到 20 步。完整仓库还保留 D01、D02 依赖和其他模型。
"""


if __name__=="__main__":
    PUBLIC.mkdir(exist_ok=True,parents=True)
    story=HERE/"part16-lab110-resume-lesson.json"
    shutil.copyfile(story,PUBLIC/"traces.json")
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",story]
    files.extend(LAB/n for n in ("requirements-cpu-win-py312.txt","b_models.py","b_inputs.py","b_probe.py",
         "d_cpu_environment.py","d_cpu_compare.py","d_checkpoint.py","d_cpu_resume.py","d_read_traces.py",
         "d_resume_lesson.py","b-layout-v1.json","d-plan-v1.json","d-profiles-v1.json"))
    files.extend(LAB/"results/materials-first-v1"/n for n in ("train.npy","train.jsonl","report.json"))
    files.extend(p for p in FIXTURE.rglob("*") if p.is_file())
    pack("dit-resume",PUBLIC/"dit-resume.zip",files,GUIDE,HERE/"part16-lab110-resume-bundle.json")
