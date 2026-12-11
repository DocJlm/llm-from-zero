"""Build a portable copy of the predeclared job from real output bytes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from part17_reader_zip import HERE, ROOT, digest, read, write

NAME = "checkpoint-selection"
PUBLIC = ROOT/"docs/public/labs"/NAME
PLAN = HERE/"lab113-selection-plan.json"
SOURCES = ["b_unified_experiment_v1.py","data_eval_v1.py","b_job_plan_v1.py","b_select_complete_v1.py", "b_select_complete_v2.py",
           "b-experiment-v1.json","B_SELECTION_ADDENDUM_V1.md","read_selection_curve.py","check_selection_schedule.py",
           "DATA_AND_EVALUATION_V1.md","results/data-v1/scenes.jsonl","results/data-v1/requests.jsonl","results/data-v1/manifest.json"]


def build(work):
    plan = read(PLAN)
    assert read(work/"execution.json")["plan_sha256"] == digest(PLAN)
    lab = Path(plan["lab"])
    members = {p:(ROOT/p).read_bytes() for p in ["LICENSE.md","THIRD_PARTY_NOTICES.md"]}
    for name in SOURCES:
        path = lab/name
        members[path.as_posix()] = (ROOT/path).read_bytes()
    steps = plan["steps"]
    guide = """十个检查点，怎样选一个

解压后，在能看到 labs 和 observed 的目录打开终端。下面第一条只需要 Python 3.10 或更新版本的标准库。
python -X utf8 labs/113-unified-multimodal/read_selection_curve.py
程序读取每步实际保存的 672 条验证预测，重新计算问答、重建、生成和编辑指标，核对所有检查点和原始输出的文件摘要。需要逐行数字时在命令末尾加 --json。

observed/train 包含这一训练条件的 2,000 条更新日志和十个检查点。每个 val 目录保存预测、指标及原始图像张量。sample.json 里指向检查点的路径已改为包内相对路径，原始元数据摘要见 ORIGIN.json。实验仅用了原方案十二个条件中的一个，评测使用验证划分。

要让正式选择程序读取张量状态，请使用 Python 3.13.7 与 PyTorch 2.9.1+cpu。以下命令从十个预定步数选择一次，并把结果写入新目录 chosen。重做时请使用另一个新目录。
"""
    guide += "python -X utf8 labs/113-unified-multimodal/b_select_complete_v2.py --runs "
    guide += " ".join(f"observed/val-{n:04d}" for n in steps) + " --output chosen\n"
    members["START.txt"] = guide.encode()
    origin = dict(plan=plan, plan_sha256=digest(PLAN), original_sample_sha256={}, normalized_field="checkpoint",
                  validation_split_only=True)
    train = work/"train"
    for name in ["run.json","updates.jsonl","completion.json"]:
        members["observed/train/"+name] = (train/name).read_bytes()
    for step in steps:
        ck = f"step-{step:06d}.pt"
        for name in [ck,ck+".sha256"]:
            members["observed/train/"+name] = (train/name).read_bytes()
        d = work/f"val-{step:04d}"
        dest = "observed/"+d.name+"/"
        meta = read(d/"sample.json")
        assert Path(meta["checkpoint"]).resolve(strict=True) == (train/ck).resolve()
        assert meta["checkpoint_sha256"] == digest(train/ck) and meta["next_step"] == step
        origin["original_sample_sha256"][str(step)] = digest(d/"sample.json")
        meta["checkpoint"] = "observed/train/"+ck
        members[dest+"sample.json"] = (json.dumps(meta, ensure_ascii=False, indent=2)+"\n").encode()
        for name, field in [("metrics.json","metrics_sha256"),("predictions.jsonl","predictions_sha256")]:
            assert digest(d/name) == meta[field]
            members[dest+name] = (d/name).read_bytes()
        for entry in (d/"predictions.jsonl").read_bytes().splitlines():
            row = json.loads(entry)
            if "raw_file" in row:
                name = Path(row["raw_file"])
                assert name.parts[0]=="raw" and len(name.parts)==2 and name.suffix==".pt"
                raw = (d/name).read_bytes()
                assert sha256(raw).hexdigest() == row["raw_sha256"]
                members[dest+name.as_posix()] = raw
    members["ORIGIN.json"] = (json.dumps(origin,ensure_ascii=False,indent=2)+"\n").encode()
    PUBLIC.mkdir(parents=True,exist_ok=True)
    final = PUBLIC/(NAME+".zip")
    with NamedTemporaryFile(dir=PUBLIC, suffix=".tmp", delete=False) as handle:
        staging = Path(handle.name)
    try:
        with ZipFile(staging,"w") as out:
            for name, value in sorted(members.items()):
                item = ZipInfo(NAME+"/"+name,(2026,12,12,0,0,0))
                item.create_system = 3
                item.external_attr = 0o100644 << 16
                out.writestr(item, value, compress_type=ZIP_DEFLATED, compresslevel=6)
        with ZipFile(staging) as z:
            assert len(z.namelist()) == len(members)
            for name,value in members.items():
                assert z.read(NAME+"/"+name) == value
        staging.replace(final)
    finally:
        staging.unlink(missing_ok=True)
    checksum = digest(final)
    (PUBLIC/"SHA256SUMS.txt").write_bytes(f"{checksum}  {final.name}\n".encode())
    receipt = dict(sha256=checksum, bytes=final.stat().st_size, members=len(members),
                   raw_tensors=sum("/raw/" in name for name in members), checkpoints=len(steps),
                   training_updates=read(train/"completion.json")["optimizer_calls_this_run"],
                   prediction_rows=sum(len(members[f"observed/val-{s:04d}/predictions.jsonl"].splitlines()) for s in steps),
                   original_sample_sha256=origin["original_sample_sha256"], plan_sha256=digest(PLAN))
    write(HERE/"selection-steps-observed-archive.json", receipt)
    print(receipt["members"],receipt["bytes"],checksum)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(strict=True))
