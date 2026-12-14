"""Bind Lab 122's original web rows to V2 by question ID and independently replay all pairings."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from part16_reader_archive import pack
from part17_reader_zip import ROOT, HERE, read, write, digest

LAB = Path("labs/122-capability-project")
ORIGINAL = ROOT/"docs/public"/LAB/"capability-project-v2.zip"
DEST = ROOT/"docs/public/labs/answer-pairs/answer-pairs.zip"
INDEX = HERE/"part17-lab122-bundle.json"
CASES = HERE/"part17-lab122-pairs.json"
REPLAY = HERE/"part17-lab122-audit.json"
DATA = ROOT/"docs/.vitepress/theme/data/answer-pairs.json"
OLD = DATA.with_name("capability-project-examples.json")
START = """第 1708 节 · 两个 2/24 的区别

只读结果时，打开 labs/122-capability-project/PAIR_ANSWERS.md。
本包还附 research/first-edition-review/part17-lab122-pairs.json，里面是六种适配设置、三种材料、两种旧任务的结果。搜 lora-17081，先看 train、copy。同一输入有两种问法，按组计数为事后分析。

要亲手从逐题记录重算，另下载 Lab122 主包 capability-project-v2.zip。把它原样放在本 START.txt 旁边，保留压缩格式。打开终端，确认能看见 labs 目录，用标准库运行下面三行。
python -B -X utf8 labs/122-capability-project/pair_answers.py capability-project-v2.zip
python -B -X utf8 labs/122-capability-project/pair_answers.py capability-project-v2.zip --model lora-17082
python -B -X utf8 labs/122-capability-project/pair_answers.py capability-project-v2.zip --split validation

配套说明中较长的主包路径用于完整仓库，在这里直接用上面的文件名。
第二版主包有两份，任选一份，传入下载的 ZIP 本身。两份的题目、回答和评分相同。
当前路径修订版的 SHA-256 为 c3c4fe4d2b9b3e8e73afae5af3d9fc18ea268b7006e0e0c48fbb6cc3a0afb7ba。
此前原版的 SHA-256 为 4eb6e72f5b5588b44a5985e7f7fafc698d3d2fd3ebc05441e7dc342923e7aacc。
输出里的 archive 记录实际读入的主包摘要。随包的 36 组结果使用路径修订版。旧脚本只认原版，请用本包里的脚本。
程序只读主包内的题目和原作答，不运行模型，不载入权重。原作答是本书 CPU 工程实验的输出，不代表公开预训练模型。
本包只含原创材料与许可说明。原理参考 LoRA https://arxiv.org/abs/2106.09685v2 和学习与保持对照 https://arxiv.org/abs/2405.09673v2 ，未迁移论文结果。见 LICENSE.md 和 THIRD_PARTY_NOTICES.md。
"""


def bind():
    old = read(OLD)
    replay = read(REPLAY)
    cases = read(CASES)
    revision = read(HERE/"lab122-reader-revision-20261214.json")
    assert digest(ORIGINAL) == revision["archive"] and revision["archive"] in START
    assert replay["stage"]["archive"] == revision["source"] and revision["source"] in START
    assert all(case["archive"] == revision["archive"] for case in cases["cases"])
    assert cases["source"] == digest(ROOT/LAB/"pair_answers.py")
    assert len(cases["cases"]) == 36 and len(replay["paired"]) == 36
    groups = {}
    count = 0
    with ZipFile(ORIGINAL) as z:
        def rows(name):
            return [json.loads(s) for s in z.read((LAB/"results"/name).as_posix()).splitlines()]
        for split in ["train", "validation", "confirmation"]:
            role = "cpu-old-"+split
            questions = rows("data-stage-v1/prepared/"+role+".jsonl")
            for q in questions:
                legacy = old["questions"][q["id"]]
                assert all(legacy[k] == q[k] for k in legacy)
                gid = (split,q["task"],q["parent_id"])
                ids = groups.setdefault(gid,{})
                assert q["template"] not in ids
                ids[q["template"]] = q["id"]
            for model in old["model_order"]:
                records = rows("generation-stage-v1/scored/"+model+"/"+role+".jsonl")
                index = {r["id"]:r for r in records}
                assert len(index) == len(records) == len(old["old_records"][model][role])
                assert set(index) == {q["id"] for q in questions}
                for r in old["old_records"][model][role]:
                    assert all(r[k] == index[r["id"]][k] for k in r)
                    count += 1
    assert count == 560 and len(groups) == 40 and all(set(v) == {"a","b"} for v in groups.values())
    assert len(old["questions"]) == 80
    for case in cases["cases"]:
        ref, = [r for r in replay["paired"] if r["name"] == case["model"]
                and r["role"] == "cpu-old-"+case["split"] and r["task"] == case["task"]]
        assert all(case["question"][k] == vals for k, vals in ref["ids"].items())
        assert case["question"]["retention"] == ref["retention"]
    return dict(archive=digest(ORIGINAL), legacy_archive=revision["source"],
                viewer=digest(OLD), cases=digest(CASES), replay=digest(REPLAY),
                answers=count, groups=[dict(split=s,task=t,parent=g,ids=ids) for (s,t,g),ids in sorted(groups.items())])


def run_archive(supplement, original):
    meta = read(INDEX)
    assert digest(supplement) == meta["sha256"] and digest(original) == read(DATA)["archive"]
    with TemporaryDirectory() as folder, ZipFile(supplement) as z:
        root = Path(folder).resolve()
        assert z.testzip() is None and sorted(z.namelist()) == sorted("answer-pairs/"+k for k in meta["members"])
        for name,h in meta["members"].items():
            dest = (root/name).resolve()
            assert dest.is_relative_to(root)
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(z.read("answer-pairs/"+name))
            assert digest(dest) == h
        target = root/original.name
        target.write_bytes(original.read_bytes())
        results = read(root/CASES.relative_to(ROOT))
        assert results == read(CASES)
        cmd = [sys.executable,"-B","-S","-X","utf8",LAB/"pair_answers.py",target.name]
        keys = set()
        for case in results["cases"]:
            args = ["--model",case["model"],"--split",case["split"],"--task",case["task"]]
            out = subprocess.check_output(cmd+args,cwd=root,timeout=30)
            assert json.loads(out) == case
            keys.add((case["model"],case["split"],case["task"]))
        assert len(keys) == 36
        for args,name,split in [([],"lora-17081","train"),(["--model","lora-17082"],"lora-17082","train"),
                                (["--split","validation"],"lora-17081","validation")]:
            default = json.loads(subprocess.check_output(cmd+args,cwd=root,timeout=30))
            assert default["model"] == name and default["split"] == split and default["task"] == "copy"
            assert default in results["cases"]
        assert digest(target) == digest(original)
        target.write_bytes(target.read_bytes()[:-1])
        proc = subprocess.run(cmd,cwd=root,capture_output=True,timeout=30)
        assert proc.returncode != 0 and "Lab 122 V2 主包校验失败".encode() in proc.stderr
        return dict(cases=len(keys),commands_from_start=3,truncated_archive_refused=True)


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    write(DATA, bind())
    pack("answer-pairs", DEST, [ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",ROOT/LAB/"PAIR_ANSWERS.md",
                               ROOT/LAB/"pair_answers.py",CASES], START, INDEX)
    (DEST.parent/"SHA256SUMS.txt").write_bytes((digest(DEST)+"  "+DEST.name+"\n").encode())
    print(run_archive(DEST,ORIGINAL))
