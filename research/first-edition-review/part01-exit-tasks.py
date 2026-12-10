"""Tie the first eight exit exercises to the curriculum plan and the current local release build."""
from collections import Counter
from importlib import import_module
from hashlib import sha256
import json
from urllib.request import build_opener, ProxyHandler
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

STEM = "part01-exit-tasks"
PLAN = ROOT / "research/curriculum-foundations.md"
CATALOG = ROOT / "docs/.vitepress/theme/data/catalog.json"
SOURCE = ROOT / "docs/zh-cn/course/01-understanding-models"


def check(cli, folder):
    stage=read(HERE / "word-diversity-summary.json")
    assert not stage["uploaded"] and stage["queries"]==465
    verifier=import_module("joint-evidence-stage")
    verifier.STEM="word-diversity"
    verifier.RECEIPT=HERE / "word-diversity-stage.json"
    work=Path(folder).resolve(strict=True)
    receipt=verifier.verify(work)
    assert receipt["commit"]==stage["staged"] and receipt["trees"]==stage["trees"]
    def frozen(path):
        return subprocess.check_output(["git","show",stage["staged"]+":"+path.relative_to(ROOT).as_posix()],cwd=ROOT)
    pages=json.loads(frozen(CATALOG))
    courses=sorted((r for r in pages if r["kind"]=="course"),key=lambda r:r["order"])
    by_id={p["id"]:p for p in pages}
    parts=Counter(p["order"]//100 for p in courses)
    assert sorted(parts)==list(range(1,18)) and len(courses)==180
    roots=[r["order"] for r in courses if not r["prerequisites"]]
    assert roots==[101]
    separate=[]
    for c in courses:
        for link in c["prerequisites"]:
            dest=by_id[link["id"]]
            if dest["kind"]=="course":
                assert dest["order"] < c["order"]
            else:
                separate.append(dict(course=c["order"],required=dest["id"],kind=dest["kind"]))
    first=courses[:8]
    assert [c["order"] for c in first]==list(range(101,109))
    plan=frozen(PLAN).decode("utf8").split("## 第一编：认识大模型",1)[1].split("第一编结业要求",1)[0]
    tasks=[s.split("|")[1].strip() for s in plan.splitlines() if s.startswith("| ") and s[2:3].isdigit()]
    assert len(tasks)==8
    tested=import_module("kimi-sparse").exercise(cli, HERE / (STEM+".js"))
    assert [run["width"] for run in tested["runs"]]==[320,1280] and not tested["errors"]
    assert len(tested["runs"][0]["finals"])==3
    for run in tested["runs"]:
        assert run["continued"]=="course/02-computer-python/files-paths-terminal"
    docs=[PLAN,CATALOG,*[ROOT / "docs/zh-cn" / (c["slug"]+".md") for c in first]]
    files=[Path(__file__),HERE/(STEM+".js"),HERE/"kimi-sparse.py",HERE/"joint-evidence-stage.py",
           HERE/"word-diversity-stage.json",HERE/"word-diversity-summary.json"]
    network=build_opener(ProxyHandler({}))
    served={}
    for chapter in first:
        file=work/"pages/zh-cn"/(chapter["slug"]+".html")
        url="http://127.0.0.1:4268/llm-from-zero"+chapter["link"]
        with network.open(url,timeout=15) as response:
            assert response.status==200 and response.read()==file.read_bytes()
        served[chapter["slug"]]=digest(file)
    docs_id=receipt["git_objects"]["docs"]
    return dict(staged=stage["staged"],doc_tree=docs_id,courses_by_part=dict(sorted(parts.items())),root_courses=roots,
                prerequisite_edges=sum(len(c["prerequisites"]) for c in courses),other_prerequisites=separate,
                plans=[dict(order=c["order"],goal=task,entry=c["slug"]) for task,c in zip(tasks,first,strict=True)],
                browser=tested,served_html=served,staged_git_files={p.relative_to(ROOT).as_posix():sha256(frozen(p)).hexdigest() for p in docs},
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in files},
                scope="17 编课程只核入口、先修 ID、课程序号和首课；第一编八节从本地分包核指定结业任务。未把入口和测试扩展为每段原文、每个编或全书正式验收。")


if __name__=="__main__":
    assert __debug__
    result=check(*sys.argv[1:])
    write(HERE/(STEM+".json"),result)
    print(result["root_courses"],result["prerequisite_edges"],len(result["plans"]))
