"""Retain the historical members and locks, update the lab handout, program, and instructions."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json
from importlib import import_module
from part17_reader_zip import HERE,ROOT,digest,read,write

def manifest(data):
    return dict(scope="all members except this manifest",files=[
        dict(path=name,bytes=len(raw),sha256=sha256(raw).hexdigest()) for name,raw in sorted(data.items())])


def revision(lab, previous, check):
    name=lab.split("/")[-1]
    slug=name[4:]
    folder=ROOT/"docs/public"/lab
    first=folder/(slug+"-v1.zip")
    latest=folder/(slug+"-v2.zip")
    assert digest(first)==previous["runs"][slug]["archive"]
    with ZipFile(first) as z:
        assert z.testzip() is None
        items={p:z.read(p) for p in z.namelist()}
        old=json.loads(items.pop("MANIFEST.json"))
        assert sorted(old['files'],key=lambda r:r["path"]) == manifest(items)["files"]
    script=lab+"/run.py"
    page="docs/zh-cn/labs/"+slug+".md"
    assert sha256(items[script]).hexdigest()==previous["runs"][slug]["script"]==digest(folder/"run.py.txt")
    assert digest(ROOT/script)==check["checks"][lab]["script"]
    assert page in items
    items[script]=(ROOT/script).read_bytes()
    items[page]=(ROOT/page).read_bytes()
    items["START.txt"]=("""第二版运行说明
这份包保留第一版的资料、参考结果和历史环境记录。修订了运行程序及实验页。
请用普通 Python 模式执行。关闭断言时会停止。请为每一次运行指定新的输出位置。
第二版复跑默认值，结果文件与旧记录逐字节相同。环境记录中的脚本校验值以当次运行使用的文件为准。
参考输出和耗时只对应有限的 CPU 教学算例。原模型研究和 GPU 实验另列在设计文档中。

""".encode()+items["START.txt"])
    items["MANIFEST.json"]=(json.dumps(manifest(items),ensure_ascii=False,indent=2)+"\n").encode()
    with ZipFile(latest,"w") as z:
        for key,raw in sorted(items.items()):
            header=ZipInfo(key,(2026,12,11,0,0,0))
            header.create_system=3
            header.external_attr=0o100644<<16
            z.writestr(header,raw,compress_type=ZIP_DEFLATED)
    (folder/"run-v2.py.txt").write_bytes(items[script])
    sums=folder/"SHA256SUMS.txt"
    for line in sums.read_text("utf8").splitlines():
        h,file=line.split()
        assert Path(file).name==file
        if file not in [latest.name,"run-v2.py.txt"]:
            assert digest(folder/file)==h
    sums.write_bytes("".join(f"{digest(p)}  {p.name}\n" for p in sorted(folder.iterdir()) if p.is_file() and p!=sums).encode())
    with ZipFile(latest) as z:
        assert z.testzip() is None and all(z.read(k)==v for k,v in items.items())
    return dict(path=latest.relative_to(ROOT).as_posix(),sha256=digest(latest),bytes=latest.stat().st_size,
                source=digest(first),program=digest(ROOT/script),members=len(items),hashes=digest(sums))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    base=read(HERE/"glm-five-downloads.json")
    tests=read(HERE/"glm-outputs-guard.json")
    revisions={lab:revision(lab,base,tests) for lab in import_module("glm-outputs-guard").LABS}
    write(Path(__file__).with_suffix(".json"),revisions)
    print([r["bytes"] for r in revisions.values()])
