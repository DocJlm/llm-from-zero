"""Inventory only. Keep previous bytes available for the historical reproduction records."""
from hashlib import sha256
from pathlib import Path
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PUBLIC=ROOT/"docs/public"
DIST=ROOT/"docs/.vitepress/dist"


def version(path):
    m=re.fullmatch(r"(.+)-v(\d+)\.zip",path)
    return (m[1],int(m[2])) if m else (path,None)


def archives(root):
    return {p.relative_to(root).as_posix() for p in (root/"labs").rglob("*") if p.suffix.lower()==".zip"}


def run():
    downloads=json.loads((HERE/"production-downloads.json").read_bytes())
    linked={row["path"]:row for row in downloads["files"]}
    assert len(linked)==downloads["archives"] and not downloads["missing"]
    files=archives(PUBLIC)
    assert files==archives(DIST) and linked.keys()<=files
    other=[]
    for path in sorted(files-linked.keys()):
        prefix,n=version(path)
        newer=[p for p in linked if version(p)[0]==prefix and n is not None and version(p)[1]>n]
        assert len(newer)==1,(path,newer)
        new=linked[newer[0]]
        body=(DIST/path).read_bytes()
        assert body==(PUBLIC/path).read_bytes()
        other.append(dict(path=path,bytes=len(body),sha256=sha256(body).hexdigest(),
                          linked=new["path"],linked_sha256=new["sha256"],source_pages=new["from_pages"]))
    return dict(scope="对照当前构建 labs 下 ZIP 和中文 HTML 的站内 ZIP 锚点。另列较低文件名版号，对比发布源与构建字节。未解包这些旧档，不判断内部等价、外部引用、运行结果或删除许可。",
                build=json.loads((HERE.parent/"first-edition-review/local-search-reuse-20261209-build.json").read_bytes())["commit"],
                archives=len(files),linked=len(linked),older=len(other),older_bytes=sum(x["bytes"] for x in other),
                older_dirs=len({Path(x["path"]).parent for x in other}),entries=other)


if __name__=="__main__":
    assert __debug__
    report=run()
    Path(__file__).with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in report.items() if k!="entries"})
