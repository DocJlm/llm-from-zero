"""Verify the six saved models and build a portable reader ZIP from the actual outputs."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import torch
from part17_reader_zip import ROOT, HERE, digest, read, write

NAME = "answer-windows"
LAB = ROOT/"labs/198-answer-windows"
PUBLIC = ROOT/"docs/public/labs"/NAME
sys.path.insert(0,str(LAB))
from cards import PLAN, heldout_items, make_cards
from check_cards import audit
from train_cards import CardEncoder, configure


def check_states(work):
    _,test=make_cards()
    checks=[]
    for seed in PLAN["seeds"]:
        for layout in PLAN["layouts"]:
            folder=work/f"{layout}-{seed}"
            configure(seed)
            model=CardEncoder()
            model.load_state_dict(torch.load(folder/"final.pt",weights_only=True,map_location="cpu"))
            model.eval()
            total=0
            with torch.inference_mode():
                for mode in ("move_record","change_query"):
                    inputs=[item[3][0] for item in heldout_items(test,mode)]
                    records=[json.loads(s) for s in (folder/(mode+".jsonl")).read_bytes().splitlines()]
                    for start in range(0,len(inputs),25):
                        a,b=model(torch.tensor(inputs[start:start+25]))
                        batch=records[start:start+25]
                        assert a.tolist()==[r["start_scores"] for r in batch] and b.tolist()==[r["end_scores"] for r in batch]
                        total+=len(batch)
            checks.append(dict(seed=seed,layout=layout,logit_pairs_recomputed=total,weights_sha256=digest(folder/"final.pt")))
    return checks


GUIDE = """一段答案跨过两扇窗

在能同时看到 labs 和 observed 的目录打开终端。以下两步只用 Python 3.10 或更新版本的标准库。
python -X utf8 labs/198-answer-windows/span_windows.py --width 7 --stride 7 --start 6 --stop 8
python -X utf8 labs/198-answer-windows/span_windows.py --width 7 --stride 5 --start 6 --stop 8
观察 containing 里有没有整段答案。start 包含在答案中，stop 是结束后第一个位置。

从固定卡片和实际保存的端点分数重新算完六组结果：
python -X utf8 labs/198-answer-windows/check_cards.py
末尾加 --json 可读出每行的分母、独立最大值的错误和五次都答对的卡数。

自行训练要把初始权重转成数组，再计算摘要。请在 64 位 Python 3.13 的独立环境里联网安装 CPU 依赖。
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -c "import torch, numpy; print(torch.arange(3).numpy())"

最后一行应打印 [0 1 2]。原实验使用 Python 3.13.7 和 PyTorch 2.9.1+cpu，单进程、单线程。每次指定新目录。seed 可用 11、29、47，layout 可用 center 或 rotate。先试一组。
python -X utf8 labs/198-answer-windows/train_cards.py --seed 11 --layout center --out my-center-11

observed 是六次原创训练的逐步日志、最终状态及留出卡逐题分数。课程数据和第三方分词器未包含在本包。许可见 LICENSE.md。

检查全局批量 25 的分片梯度时，用训练环境运行下面这条命令，仍只使用 CPU。输出与 research/first-edition-review/answer-windows-partitions.json 对照。设计见 labs/198-answer-windows/RESOURCE_AND_RECOVERY.md。
python -X utf8 labs/198-answer-windows/check_batch_weights.py

若要核对台大 HW7 的 4,131 道验证题，可另用含 PyTorch 2.9.1+cpu、transformers 4.57.3 与 tokenizers 0.22.1 的环境。下面这条可选命令会首次联网，把缺少的课程数据、Notebook 和分词器文件下载到 .references，并逐件校验摘要。没有权重下载。资料齐全后去掉 --fetch 可离线重算。
python -X utf8 research/reading/leedl-hw7-windows-20261212.py --fetch --replay
"""


def archive(files):
    buf=BytesIO()
    with ZipFile(buf,"w") as z:
        for path,value in sorted(files.items()):
            info=ZipInfo(NAME+"/"+path,(2026,12,12,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,value,compress_type=ZIP_DEFLATED,compresslevel=6)
    return buf.getvalue()


def build(work):
    summary=audit(work)
    checks=check_states(work)
    files={"START.txt":GUIDE.encode()}
    for file in [ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",*[LAB/n for n in
                 ("cards.py","span_windows.py","train_cards.py","check_cards.py","check_batch_weights.py","plan.json","README.md","RESOURCE_AND_RECOVERY.md")],
                 HERE/"answer-windows-partitions.json",
                 ROOT/"research/reading/leedl-hw7-windows-20261212.py",
                 ROOT/"research/reading/leedl-hw7-windows-20261212.json",
                 ROOT/"research/manifests/leedl-hw7-original-20261212.json"]:
        files[file.relative_to(ROOT).as_posix()]=file.read_bytes()
    for result in summary["runs"]:
        name=f"{result['layout']}-{result['seed']}"
        folder=work/name
        for filename in ("final.pt","run.json","updates.json","change_query.jsonl","move_record.jsonl"):
            files[f"observed/{name}/{filename}"]=(folder/filename).read_bytes()
    raw=archive(files)
    assert raw==archive(files)
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist())==len(files) and z.testzip() is None
        for path,value in files.items():
            assert z.read(NAME+"/"+path)==value
    PUBLIC.mkdir(parents=True,exist_ok=True)
    (PUBLIC/(NAME+".zip")).write_bytes(raw)
    checksum=sha256(raw).hexdigest()
    (PUBLIC/"SHA256SUMS.txt").write_bytes((checksum+"  "+NAME+".zip\n").encode())
    write(HERE/"answer-windows-models.json",dict(plan_commit="25a49b467d2944f5ed5cf91d59f791a0be2ee801",
          plan_sha256=digest(LAB/"plan.json"),summary=summary,checkpoint_checks=checks,
          archive=dict(sha256=checksum,bytes=len(raw),members={p:sha256(b).hexdigest() for p,b in sorted(files.items())})))
    print(checksum,len(raw),len(files),sum(v["logit_pairs_recomputed"] for v in checks))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observed",type=Path)
    build(parser.parse_args().observed.resolve(strict=True))
