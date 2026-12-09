"""Provide all seeds for the first fixed test group. Export RGB without display transforms."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/112-video-generation"
BASE=HERE/"part16-lab112"
PUBLIC=ROOT/"docs/public/labs/video-motion"
sys.path.insert(0,str(LAB))
from b_read_motion import inputs, GROUP, sha, frame, check

GUIDE="""Lab112 · 九帧里有几帧是预测的？

解压后进入同时含有 labs、research、docs 的目录。先用 Python 3.12 标准库从零复算，不需要下载模型。

python -B -S -X utf8 labs/112-video-generation/a_mechanisms.py --output my-a
python -B -S -X utf8 labs/112-video-generation/b_read_splits.py
python -B -S -X utf8 labs/112-video-generation/b_read_motion.py
python -B -S -X utf8 labs/112-video-generation/b_read_motion.py --clip coupled-47-109-x24_y40_teal_right_s3

第一条在新目录生成七组算例。第二条重画两版的 4680 帧，检查像素摘要与集合，找旧版泄漏例子。第三条核对网页全部 144 段预测及六段目标，按原颜色与包围盒规则重新计数。第四条另看速度外推的一段。

片段键依次为架构、训练种子、采样种子和条件。取固定测试清单的第一个首帧组，保留常规速度 1、2 和外推速度 3，方向各有左、右。条件文件名末尾的 s3 表示每帧 3 像素。每段 .rgb 是连续 9 张 64×64 图，按帧、行、列、RGB 三通道排列，每通道 1 字节，没有文件头。首帧是已知输入。评分只用后 8 帧。没有可用定位时 horizontal_mae 为 null。

本包包含固定场景组在联合条件下的所有训练和采样种子。完整实验的其他场景与消融放在本书仓库。训练作业六个，每个候选对应 160 次验证采样。selection.json 收录验证排序和六个正式选择。包内 .pt 为本书原创小模型的已选 CPU 检查点，只载入可信来源的文件。

如果需要从权重重新生成两段，使用单独环境，联网下载下列依赖。参考平台为 Windows x86-64 与 CPython 3.12。若已有相同环境，可直接设置 $py。

py -3.12 -m venv .venv
$py = '.venv/Scripts/python.exe'
& $py -m pip download --no-deps --require-hashes -r labs/110-diffusion-transformer/requirements-cpu-win-py312.txt --dest wheels
& $py -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 pillow==12.0.0 packaging
& $py -m pip check
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
& $py -B -X utf8 labs/112-video-generation/b_replay_motion.py
& $py -B -X utf8 labs/112-video-generation/b_replay_motion.py --condition x24_y40_teal_right_s3 --train-seed 47 --sample-seed 109

生成程序用 32 步 Euler 更新，对逐帧版和时间耦合版分别核对保存的 RGB。不同软件或硬件可能产生舍入差异。即使复现成功，仍要检查定位结果。复现一段失败输出并不会把它变成成功样本。
"""


def read(p):
    return json.loads(p.read_bytes())


def main():
    PUBLIC.mkdir(exist_ok=True,parents=True)
    source=BASE/"selection-v1/selection.json"
    marker=source.with_name("COMMITTED.json")
    assert read(marker)["selection"]==sha(source.read_bytes())
    selection=read(source)
    files=[source,marker,ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",
           ROOT/"labs/110-diffusion-transformer/requirements-cpu-win-py312.txt"]
    files.extend(LAB/f for f in ("a_mechanisms.py","A_SPEC_V1.md","a-inputs-v1.json","a-expected-v1.json",
                                "b_read_splits.py","b_read_motion.py","b_replay_motion.py","b_flow_experiment_v1.py",
                                "b_build_data_v2.py","b-data-inputs-v2.json","b-experiment-v1.json",
                                "results/b-data-family-v2/clips.jsonl","results/b-data-first-v1/clips.jsonl"))
    bundle=dict(group=GROUP,choices={},targets={},clips={})
    subset=inputs()
    for rid,row in subset.items():
        raw=b"".join(frame(x,y,row["color"]) for x,y in row["positions"])
        assert sha(raw)==row["clip_rgb_sha256"]
        (PUBLIC/(rid+".rgb")).write_bytes(raw)
        bundle["targets"][rid]=sha(raw)
    for name,choice in selection["choices"].items():
        step=choice["step"]
        bundle["choices"][name]=step
        checkpoint=BASE/"training-v1"/name/f"step-{step:06}.pt"
        assert sha(checkpoint.read_bytes())==choice["checkpoint"]
        files.extend([checkpoint,checkpoint.with_suffix(".pt.sha256")])
        for split in ("test","test_speed_ood"):
            root=BASE/"held-v1"/name/(split+"--joint")
            report=read(root/"report.json")
            assert sha((root/"report.json").read_bytes())==read(root/"COMMITTED.json")["report"]
            assert report["selection"]==sha(source.read_bytes()) and report["checkpoint"]==choice["checkpoint"]
            rows=(root/"records.jsonl").read_bytes()
            assert sha(rows)==report["log"] and sha((root/"clips.zip").read_bytes())==report["archive"]
            with ZipFile(root/"clips.zip") as z:
                for line in rows.splitlines():
                    r=json.loads(line)
                    if r["id"] not in subset:
                        continue
                    assert r["mode"]=="joint" and r["status"]=="ok"
                    key=f"{name}-{r['seed']}-{r['id']}"
                    member=z.read(r["file"])
                    assert sha(member)==r["sha256"]
                    arr=np.load(io.BytesIO(member),allow_pickle=False)
                    assert arr.dtype==np.uint8 and arr.shape==(9,64,64,3)
                    (PUBLIC/(key+".rgb")).write_bytes(arr.tobytes())
                    bundle["clips"][key]=dict(step=step,sha256=sha(arr.tobytes()),npy_sha256=r["sha256"],
                        frames=[{k:f[k] for k in ("area","box","valid")} for f in r["metrics"]["frame_details"]],
                        success=r["metrics"]["task_success"])
    index=PUBLIC/"index.json"
    index.write_bytes((json.dumps(bundle,separators=(",",":"),allow_nan=False)+"\n").encode())
    assert len(check())==144
    files.extend(PUBLIC/(k+".rgb") for k in [*bundle["clips"],*bundle["targets"]])
    files.append(index)
    pack("video-motion",PUBLIC/"video-motion.zip",files,GUIDE,HERE/"part16-lab112-bundle.json")


if __name__=="__main__":
    main()
