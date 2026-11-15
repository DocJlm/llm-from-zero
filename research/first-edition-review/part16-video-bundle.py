"""Assemble the standalone Lab107 source, decoded evidence, answers and reader instructions."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
NAME = "video-time-evidence"
DEST = ROOT/"docs/public/labs"/NAME/(NAME+".zip")

START = """第 1611 节 · 视频里的先后关系怎样保留

解压后从能看到 labs、docs、research 的目录运行下列命令。每次为新实验选择还不存在的输出目录。
docs/public/labs/video-selection/B01-preview.mp4 是网页播放版。模型实际收到的像素来自 labs/107-video-time-evidence/results/media-first-v1/B01.mkv。research/first-edition-review/part16-video-record 保存了原问题、每个条件的输入张量、源帧、时间文字和生成 token。

先用 Python 标准库检查时间轴：
python -B -X utf8 labs/107-video-time-evidence/timeline_probe.py --output labs/107-video-time-evidence/results/my-timeline

用 NumPy、Pillow 和 PATH 中的 FFmpeg、ffprobe 复核输出、反排像素，或在新目录重建 PNG 和 H.264 预览：
python -B -X utf8 research/first-edition-review/part16-video-check.py
python -B -X utf8 research/first-edition-review/part16-video-media.py --out my-preview

完整的七种媒体编码、抽帧、音画对齐和裁剪复跑在下面这条命令。它按 media-plan-v1.json 校验历史 FFmpeg/ffprobe 的二进制字节身份。如果安装了别的构建，可先用上面的逐像素核对入口。
python -B -X utf8 labs/107-video-time-evidence/media_probe.py --output labs/107-video-time-evidence/results/my-media

模型路线使用独立环境。本次使用 CPython 3.13、CPU PyTorch 2.9.1、TorchVision 0.24.1、Transformers 4.57.3、NumPy 2.3.5、Pillow 12.3.0、tokenizers 0.22.1、safetensors 0.7.0。在新环境内安装：
python -m pip install torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install transformers==4.57.3 numpy==2.3.5 pillow==12.3.0 tokenizers==0.22.1 safetensors==0.7.0

只准备视频处理器的固定文件、重跑三种真实输入：
python research/first-edition-review/part16-video-assets.py --fetch
python -B -X utf8 research/first-edition-review/part16-video-input.py --out my-inputs

要实际生成回答，再取固定的 4.26 GB 权重。推理时临时写入约 8.51 GB 的 FP32 文件，--scratch 可指向有足够空间的现有目录。模型使用 CPU 单线程，可能耗时。输入原文、像素、时间和 token 原样保存，标准答案只在生成之后核对。
python research/first-edition-review/part16-video-assets.py --weights my-weights/model.safetensors --fetch
python -B -X utf8 research/first-edition-review/part16-video-answer.py --weights my-weights/model.safetensors --inputs my-inputs --out my-answers

要复跑 VideoMAE、Qwen3-VL 和 TimeSformer 的有限结构核对，再准备附加的小文件。以下使用各自冻结的材料，最后一条只省略历史检索 API 回执，仍逐文件校验全部上游源码和 wheel：
python research/first-edition-review/part16-video-assets.py --finite --fetch
python -B -X utf8 labs/107-video-time-evidence/videomae_c1_probe.py --output labs/107-video-time-evidence/results/my-videomae
python -B -X utf8 labs/107-video-time-evidence/qwen3vl_c2_probe.py --output labs/107-video-time-evidence/results/my-qwen
python -B -X utf8 labs/107-video-time-evidence/timesformer_c3_probe.py --runtime-only --out labs/107-video-time-evidence/results/my-timesformer

完整 D 方案及各设备实验条件在 labs/107-video-time-evidence/D_SPEC_V1.md。此包附带作者材料和报告，固定上游源码、依赖、模型权重由准备程序单独校验。许可见 LICENSE.md 和 THIRD_PARTY_NOTICES.md。
"""


def main():
    lab = ROOT/"labs/107-video-time-evidence"
    paths = [ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md",
             ROOT/"docs/zh-cn/course/16-multimodal/video-time-evidence.md",
             ROOT/"docs/.vitepress/theme/components/VideoFrameEvidence.vue"]
    for name in ("video-timeline-freeze-acceptance-v1","video-media-freeze-acceptance-v1","video-videomae-freeze-acceptance-v1",
                 "video-qwen3vl-c2-freeze-acceptance-v1","video-integration-acceptance-v1"):
        paths.append(ROOT/"research"/(name+".json"))
    for name in ("timesformer-code","timesformer-runtime","qwen3vl-c2-runtime-source"):
        paths.append(ROOT/"research/manifests"/("multimodal-video-"+name+"-v1.json"))
    for name in ("intake-design","timeline-runtime","media-runtime","videomae-c1-runtime","videomae-primary",
                 "qwen3vl-c2-runtime","timesformer-c3-runtime","d-resources","whole-chapter-review"):
        paths.append(ROOT/"research/reading"/("multimodal-video-"+name+"-v1.md"))
    for name in ("input","answer","assets","check","media"):
        paths.append(HERE/("part16-video-"+name+".py"))
    for folder in (lab, HERE/"part16-video-record", ROOT/"docs/public/labs/video-selection"):
        for p in folder.rglob("*"):
            parts=p.relative_to(folder).parts
            if not p.is_file() or "__pycache__" in parts or (parts[0]=="results" and not parts[1].endswith("-v1")):
                continue
            paths.append(p)
    pack(NAME, DEST, paths, START, HERE/"part16-video-bundle.json")
    diffusion_pack()


def diffusion_pack():
    lab=ROOT/"labs/108-image-diffusion"
    material=lab/"results/b-materials-first-v1"
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    paths += [lab/name for name in ("b_oracle.py","b_materials.py","b-plan-v1.json","b-design-v1.json")]
    paths += [material/name for name in ("b-design-v1.json","b-plan-v1.json","b1-test.npy","schedule.json","report.json")]
    paths += [HERE/name for name in ("part16-diffusion-oracle-check.py","part16-diffusion-oracle-check.json",
                                     "part16-diffusion-oracle-figure.py")]
    paths += [p for p in (HERE/"part16-diffusion-oracle").rglob("*") if p.is_file()]
    paths += list((ROOT/"docs/public/labs/diffusion-oracle").glob("seed-*.png"))
    instructions="""1612 · 八峰分布的解析采样

每步使用已知分布的条件均值预测噪声。六个 B04 作业比较同一批初始点在 DDPM256、DDIM64 和 DDIM16 下的结果。两组种子各有 2048 个原始槽位，报告中的 mode_counts_and_invalid 最后一列是落在所有半径 0.35 圆外或非有限的槽数。samples.npz 的 x0 为实际最终点，x256 为起点，assignment 的 8 表示无效。

在含有 labs 和 research 的目录运行。参考环境使用 CPU Torch 2.9.1、NumPy 2.3.5 和 Pillow；重绘三联图还需要 Matplotlib。原始测试点和 float64 调度随包提供。
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install numpy==2.3.5 Pillow matplotlib
python -B -X utf8 labs/108-image-diffusion/b_oracle.py --jobs all-b04 --out my-jobs
python -B -X utf8 research/first-edition-review/part16-diffusion-oracle-check.py --results my-jobs --out my-check.json
python -B -X utf8 research/first-edition-review/part16-diffusion-oracle-figure.py --out my-figures

第三条使用新的输出目录，默认每项预算 600 秒，可用 --wall-seconds 调整。--jobs 也可仅列明确的作业 ID，如 B04-B1-ddim16-11。核对器默认复查完整六项；逐点计数并用独立 float64 公式核 3 个固定槽位的整条逆向链。最后一条从包内已保存的六组点重画，显示每一个输出。训练网络、条纹图和开放图像模型各有独立实验。
"""
    name="diffusion-oracle"
    pack(name,ROOT/"docs/public/labs"/name/(name+".zip"),paths,instructions,HERE/"part16-diffusion-oracle-bundle.json")


def pack(bundle_name, destination, paths, instructions, manifest):
    members={p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
    members["START.txt"]=instructions.encode()
    destination.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(destination,"w") as out:
        for name,data in sorted(members.items()):
            entry=ZipInfo(bundle_name+"/"+name,(2026,11,15,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            out.writestr(entry,data,compress_type=ZIP_DEFLATED)
    with ZipFile(destination) as archive:
        assert archive.testzip() is None and len(archive.namelist())==len(members)
        for k,v in members.items():
            assert archive.read(bundle_name+"/"+k)==v
    report=dict(archive=destination.relative_to(ROOT).as_posix(),bytes=destination.stat().st_size,sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                members={k:hashlib.sha256(v).hexdigest() for k,v in sorted(members.items())})
    manifest.write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(len(members),report["bytes"],report["sha256"])


if __name__=="__main__":
    main()
