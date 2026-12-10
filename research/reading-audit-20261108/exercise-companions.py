"""Reconcile named homework companions outside the existing text, notebook and PDF inventories."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
NAME = re.compile(r"(?:homework|assignment|exercises?|problem[-_ ]?sets?|(?:^|/|[-_])hw\d+|课后|练习|习题|作业)",re.I)


def inventory():
    candidates = {}
    for path in sorted((RESEARCH / "manifests").glob("datawhalechina--*.json")):
        manifest=json.loads(path.read_bytes())
        for f in manifest["files"]:
            name=f["path"]
            if NAME.search(name) and Path(name).suffix.lower() not in {".md",".mdx",".rst",".ipynb",".pdf"}:
                candidates[manifest["repository"],manifest["commit"],name]=f
    notes=defaultdict(list)
    for p in sorted((RESEARCH / "reading").glob("*.jsonl")):
        with p.open("rb") as stream:
            for line,raw in enumerate(stream,1):
                if b"datawhalechina/" not in raw:
                    continue
                r=json.loads(raw.decode("utf-8-sig"))
                if not isinstance(r,dict):
                    continue
                key=tuple(r.get(field) for field in ("repository","commit","path"))
                if not all(isinstance(s,str) for s in key) or key not in candidates:
                    continue
                notes[key].append(dict(file=p.name,line=line,status=r.get("status"),
                                       has_scope=bool(r.get("read_scope") or r.get("scope"))))
    rows=[]
    for key,f in sorted(candidates.items()):
        repo,commit,path=key
        rows.append(dict(repository=repo,commit=commit,path=path,blob=f["blob_sha"],bytes=f["bytes"],
                         extension=Path(path).suffix.lower(),exact_records=notes[key]))
    by_extension={}
    for ext,count in sorted(Counter(row["extension"] for row in rows).items()):
        by_extension[ext]=dict(paths=count,with_record=sum(bool(r["exact_records"]) for r in rows if r["extension"]==ext))
    return dict(scope="文件名或目录名含作业提示词的候选，不含已另查的正文、Notebook、PDF。记录连接仅比较仓库、版本、路径；没有精确记录不证明未读，有记录不证明内容或练习通过。此扫描可能遗漏名称未标练习的附件，也会纳入图片及产物。",
                paths=len(rows),with_exact_record=sum(bool(r["exact_records"]) for r in rows),
                by_extension=by_extension,new_tutorial_credit=0,rows=rows)


if __name__=="__main__":
    report=inventory()
    print(json.dumps(report,ensure_ascii=False,indent=2))
