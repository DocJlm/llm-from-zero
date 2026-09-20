"""Execute each prose block independently and check draft metadata/links."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

ROOT=Path(__file__).resolve().parents[2]
DRAFT=ROOT/"research/reading/architecture-scaling-drafts"
FINAL=ROOT/"docs/zh-cn/course/09-modern-architectures"


def verify():
    known={}
    for folder in (ROOT/"docs/zh-cn",DRAFT):
        for path in folder.rglob("*.md"):
            found=re.search(r"^id:\s*(\S+)",path.read_text(encoding="utf-8"),re.M)
            if found: known[found.group(1)]=path
    blocks,links,metas=[],[],[]
    with tempfile.TemporaryDirectory(prefix="lab41-prose-") as temp:
        for name,order in (("architecture-budgets.md",901),("scaling-laws.md",902)):
            path=DRAFT/name
            text=path.read_text(encoding="utf-8")
            meta=yaml.safe_load(text.split("---",2)[1])
            assert meta["kind"]=="course" and meta["order"]==order
            assert meta["id"] in known
            prose=re.sub(r"```.*?```","",text,flags=re.S)
            assert len(re.findall(r"^# ",prose,re.M))==1
            assert text.count("<details>")==text.count("</details>")==6
            assert text.count("<summary>")==text.count("</summary>")==6
            for rid in meta["related"]+[p["id"] for p in meta["prerequisites"]]:
                assert rid in known,(path,rid)
            for p in meta["prerequisites"]:
                target=(ROOT/"docs"/(p["link"].lstrip("/")+".md")) if p["link"].startswith("/zh-cn/") else DRAFT/(p["link"][2:]+".md")
                assert target.is_file(),(name,p["link"])
                found=re.search(r"^id:\s*(\S+)",target.read_text(encoding="utf-8"),re.M)
                assert found.group(1)==p["id"],(p,found.group(1))
            for url in re.findall(r"\]\((/zh-cn/[^)#]+|\./[^)#]+)(?:#[^)]*)?\)",text):
                target=(ROOT/"docs"/(url.lstrip("/")+".md")) if url.startswith("/zh-cn/") else DRAFT/(url[2:]+".md")
                assert target.is_file(),(name,url)
                links.append({"page":name,"link":url})
            for i,code in enumerate(re.findall(r"```python\s*\n(.*?)\n```",text,re.S),1):
                test=Path(temp)/f"{path.stem}-{i}.py"
                test.write_text(code,encoding="utf-8")
                result=subprocess.run([sys.executable,"-X","utf8",str(test)],cwd=temp,text=True,encoding="utf-8",capture_output=True,check=True)
                assert not result.stderr,result.stderr
                blocks.append({"page":name,"block":i,"stdout":result.stdout})
            metas.append({"page":name,"id":meta["id"],"order":order,"answer_containers":6,
                          "sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
        assert len(blocks)==6
        assert blocks[0]["stdout"].strip()=="126 144 282 684"
        assert blocks[1]["stdout"].strip()=="19392 7168 26560 7968000"
        assert blocks[2]["stdout"].splitlines()==["448 1368","24.0 MiB"]
        assert blocks[3]["stdout"].splitlines()==["N=25M, D=400M, function=2.200000","N=50M, D=200M, function=2.131371","N=100M, D=100M, function=2.200000"]
        assert blocks[5]["stdout"].strip()=="500 305.078125 320.921"
        lab=ROOT/"labs/41-architecture-scaling"
        check=subprocess.run([sys.executable,"-X","utf8",str(lab/"check_examples.py")],cwd=temp,text=True,encoding="utf-8",capture_output=True,check=True)
        independent=subprocess.run([sys.executable,"-X","utf8",str(lab/"verify_saved.py")],cwd=temp,text=True,encoding="utf-8",capture_output=True,check=True)
    return {"status":"passed","date":"2026-09-20","metadata":metas,"links":links,"python_blocks":blocks,
            "checks_stdout":check.stdout,"checks_stderr":check.stderr,"independent_saved_recalculation":json.loads(independent.stdout),
            "answers":"12 containers structurally counted; author separately read/recalculated all 12 answers, not proven by counting containers",
            "scope":"6 independent Python prose blocks and full checks/independent saved verification from alternate temporary cwd; no website build/UI/GPU/training"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=verify()
    if args.out:
        with args.out.open("x",encoding="utf-8") as f:
            f.write(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
