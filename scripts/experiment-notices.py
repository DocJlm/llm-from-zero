"""Generate the reader's offline ZIP notice index from the distributed artifacts.

Run from this checkout after npm run catalog. Default: verify only. --write
updates the three reader files and the site download-size table. --report additionally saves dated review data.
No code in any inspected package is imported or executed.
"""
from argparse import ArgumentParser
from base64 import urlsafe_b64encode
from collections import Counter
import csv
from hashlib import sha1, sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import re
import tarfile
from typing import NamedTuple
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/"docs/public"
TARGET=PUBLIC/"notices"
PLAN=ROOT/"scripts/pages-downloads.json"
CHECKS=PUBLIC/"labs/archive-checksums.txt"
LICENSE=ROOT/"LICENSE.md"
NOTICE=ROOT/"THIRD_PARTY_NOTICES.md"
PRINCIPAL={"LICENSE.md","LICENSE","BOOK-LICENSE.txt","BOOK-LICENSE.md"}
EXTRA={"SOURCES.md","SOURCE-NOTES.txt","THIRD_PARTY_NOTICES.md","SOURCE-LICENSE.txt","LICENSE-Qwen3-configs.txt",
       "license-sources.json","SOURCE-MANIFEST.json","DiT-CC-BY-NC-4.0.txt","diffusers-Apache-2.0.txt",
       "guided-diffusion-MIT.txt","browser-MIT.txt"}
CC=re.compile(r"BY[ _-]NC[ _-]SA",re.I)
ASSISTANT="llm_study_assistant-0.1.0.dev1-py3-none-any.whl"
MULTI="llm-evidence-assistant-0.1.0.dev2-local.zip"
TEXT="assistant-workbook.zip"
MIT={"operation-order-v1.zip","revision-ledger-v1.zip","shop-count-v1.zip"}
# The location is part of the assertion. A mention of a third party's terms
# (for example LeeDL's) does not assign a licence to the book's code.
IN_TEXT={
    MULTI:("INSTALL.md","Python运行层与界面素材"),
    "sao-credit-v1.zip":("lab134/SOURCE-NOTES.txt","原创实验"),
    "mhc-mixing-v1.zip":("lab135/SOURCE-NOTES.txt","原创实验"),
    "lightning-state-v2.zip":("lab136/SOURCES.md","本项目教材"),
    "script-state.zip":("labs/200-script-state/README.md","本书原创程序"),
}
SOURCE_ONLY={
    "indexpool-v1.zip":("lab133/README.md","lab133/MANIFEST.json"),
    "preserve-edits-complete-cpu-v1.zip":("151-preserve-edits/SOURCES.md",),
    "turning-boat-complete-cpu-v1.zip":("152-turning-boat/SOURCES.md",),
    "ptq-package-v1.zip":("README.md","manifest.json"),
    "scorer-package-v2.zip":("README.md","manifest.json"),
    "inference-cpu-record.zip":("inference-cpu-record/provenance.json",),
    "meta-step.zip":("labs/201-meta-step/README.md",),
    "parallel-pairs.zip":("labs/34-data-pipeline/parallel/README.md",),
}
# Re-check the contents and TIPS before keeping these descriptions for a replacement ZIP.
REVIEWED_SOURCE_DIGESTS={
    "indexpool-v1.zip":"ae5dd45a2c24360848978a98c07466d32feecd1f25a2f759fa480a05d2f8fa86",
    "inference-cpu-record.zip":"f971c9909e1f49d0287fbe35f9b5d20326c3f19aa2f745b654b0e9c0399797d3",
    "meta-step.zip":"96ffac9ec9c468aa5889f65e463b771df450f0d34ba0f5c2ac8eb42d7d9b14e8",
    "parallel-pairs.zip":"b0734a95f37bc2e552b6e5493b71966e58052137b9d17811c2d8d601a303500b",
    "preserve-edits-complete-cpu-v1.zip":"9728510bc7893249ded94f073ab95d4d90af5c12225df3e1f291cebbdb8a627e",
    "ptq-package-v1.zip":"42794d108abe109559c3420707d49b1ccd74904a7356f88b18100337b16228f9",
    "scorer-package-v2.zip":"3cad90d150bd1cebbfd94fc7cba3c815c407d6b14c40201aa250dd3b2a908a46",
    "turning-boat-complete-cpu-v1.zip":"f65726020e4c1be24ba5d71f7618e0c56edc4b8451b95fe0d3411bc1ec711b56",
}
VERSIONS=ROOT/"docs/.vitepress/notice-versions.json"
# These three declarations refer to their own lab's inputs and dependencies.
LOCAL_NOTICES={
    "mimo-evidence-v1.zip":"c8ad67c9dcddfab8ff777cc0232d156deed58a425cb0d94bd2032f33b636ab47",
    "neural-networks-v1.zip":"78e32903869d4f301d79b3a0cc40da399dd3461b36bc7f0b9389496f1ddf8e8b",
    "seed-code-companion-v1.zip":"87361f28706b1f1cfcec0a816fa2dd90987735582f6e47ba2f3d34d85b02d44b",
}
TIPS={
    "two-counter-source-v2.zip":"Lab158。三个内嵌 ZIP 的 LICENSE.md 都提到来源说明。请保留外层的 THIRD_PARTY_NOTICES.md。",
    MULTI:"Lab114。用安装包内同一组的两个 wheel，核对 SHA256SUMS.json。勿与 Lab96 混用。此条只涉及软件安装包。",
    TEXT:"Lab95 的 raw 和 negative-raw 保存固定输入。Lab96 用 dist/ 下的 wheel。它和 Lab114 中的基础 wheel 同名，但文件摘要不同。",
    "indexpool-v1.zip":"Lab133。十个 PT 文件保存合成数据和本书小模型的训练结果，不含 GLM 权重。训练需要 PyTorch 和 NumPy。用 MANIFEST.json 对照包内路径和原文件。独立重启练习另见仓库 labs/133-index-pool/RESTART.md。",
    "preserve-edits-complete-cpu-v1.zip":"Lab151。格子图、指令与评分由本书制作。包内有程序、运行记录和 4,794 张 PNG，没有模型检查点。参考项目与复现范围见 SOURCES.md。",
    "turning-boat-complete-cpu-v1.zip":"Lab152。纸船像素、任务与评分由本书制作。包内有程序、运行记录、18,748 张 PNG 和 8 份 GIF，没有模型检查点。参考工作见 SOURCES.md。",
    "star-surface-workflow-v1.zip":"Lab154。五个内嵌 ZIP 与源文件一起保存，查外层 BOOK-LICENSE.txt 和 PACKAGE_README.md。",
    "ptq-package-v1.zip":"Lab156。量化包有 16 条输入、候选、两个 PT 文件和四个 qpack，不含 truth.jsonl。前 8 条题面与评分包相同。分目录解压，来源见仓库 labs/156-reservation-translation/README.md。",
    "scorer-package-v2.zip":"Lab156。评分包带 truth.jsonl 和 7 条手写回答，没有模型权重。8 条题面与量化包的前 8 条相同。分目录解压，来源见仓库 labs/156-reservation-translation/README.md。",
    "inference-cpu-record.zip":"Lab80、81。CPU 运行记录含 27 份响应体，不含模型权重。provenance.json 记录 Qwen3-0.6B-GGUF 和 llama.cpp 版本。attempt/plan.json 登记的是采集时的 client.py，与现用实验包有别。",
    "meta-step.zip":"Lab201。README.md 说明一维回归例子的来源。印刷报价和程序由本书编写，MAML 论文提供方法背景，包里没有论文的训练数据。",
    "parallel-pairs.zip":"Lab34。六张卡片和对照程序由本书编写。README.md 中的 CC 声明指向 LeeDL 上游，包内没有附上游课件。",
    "speech-clock.zip":"LibriSpeech 样本另查 SOURCE-LICENSE.txt。Vassil Panayotov，2014，CC BY 4.0。",
    "model-family-experiments.zip":"Lab24 的八份 Qwen3 配置另有 Apache 2.0 原文和来源清单。",
    "dit-gradients.zip":"Lab110 的软件和参考资料另见包内 licenses/，其中有三份不同的原许可。",
}
LABELS={"root":"全书声明","own":"包内 CC 声明","mit":"包内 MIT 声明","text":"说明中列出全书许可","source":"查来源记录"}


def need(value,detail):
    if not value:
        raise ValueError(detail)


def sha(data):
    return sha256(data).hexdigest()


def file_sha(path, oid=None):
    h=sha256()
    with path.open("rb") as f:
        if oid is not None:
            size=os.fstat(f.fileno()).st_size
            blob=sha1(f"blob {size}\0".encode("ascii"),usedforsecurity=False)
        for block in iter(lambda:f.read(1<<20),b""):
            h.update(block)
            if oid is not None:
                blob.update(block)
    if oid is not None:
        need(blob.hexdigest()==oid,path.name+" differs from the Git index")
    return h.hexdigest()


def wheel(content):
    with ZipFile(BytesIO(content)) as z:
        names=z.namelist()
        need(len(names)==len(set(names)),"repeated wheel member")
        record,=[n for n in names if n.endswith(".dist-info/RECORD")]
        rows=list(csv.reader(StringIO(z.read(record).decode("utf8"))))
        need(len(rows)==len(names) and {r[0] for r in rows}==set(names),record)
        files={}
        for name,tag,count in rows:
            raw=z.read(name)
            if name==record:
                need(not tag and not count,record)
            else:
                expected=urlsafe_b64encode(sha256(raw).digest()).decode("ascii").rstrip("=")
                need(tag=="sha256="+expected and int(count)==len(raw),name)
            files[name]=sha(raw)
        return files


def embedded(name,raw):
    if name.endswith(".tar.gz"):
        with tarfile.open(fileobj=BytesIO(raw),mode="r:gz") as tar:
            files={r.name:sha(tar.extractfile(r).read()) for r in tar if r.isfile()}
    elif name.endswith(".whl"):
        files=wheel(raw)
    else:
        with ZipFile(BytesIO(raw)) as z:
            files={n:sha(z.read(n)) for n in z.namelist() if not n.endswith("/")}
    return dict(path=name,sha256=sha(raw),size=len(raw),members=len(files),
                record_checked=name.endswith(".whl"),
                notices={k:v for k,v in sorted(files.items()) if "/licenses/" in k or PurePosixPath(k).name in
                         PRINCIPAL|EXTRA|{"NOTICE.md"}}),files


def policy(z,paths,filename,book):
    found=sorted((n for n in paths if PurePosixPath(n).name in PRINCIPAL),key=lambda s:(s.count("/"),s))
    if found:
        need(filename not in IN_TEXT and filename not in SOURCE_ONLY,filename+" now has a standalone declaration")
        data=z.read(found[0])
        if sha(data)==book:
            kind="root"
        elif filename in MIT:
            need("采用MIT许可" in data.decode("utf8"),filename)
            kind="mit"
        else:
            need(CC.search(data.decode("utf8")),filename+" review its terms")
            kind="own"
        return kind,found
    if filename in IN_TEXT:
        member,phrase=IN_TEXT[filename]
        lines=z.read(member).decode("utf8").splitlines()
        need(any(phrase in s and CC.search(s) for s in lines),member)
        return "text",[member]
    need(filename in SOURCE_ONLY,filename+" needs source review")
    for member in SOURCE_ONLY[filename]:
        need(member in paths,member)
    return "source",list(SOURCE_ONLY[filename])


class IndexedZip(NamedTuple):
    oid: str
    omitted: bool


def indexed_archives():
    """List staged and unchanged archives, including those not materialized in sparse checkout."""
    entries={}
    output=subprocess.check_output(['git','ls-files','-t','--stage','-z','--','docs/public/labs'],cwd=ROOT)
    for item in output.split(b'\0'):
        if not item.lower().endswith(b'.zip'):
            continue
        info,raw=item.split(b'\t',1)
        flag,mode,oid,stage=info.split()
        name=raw.decode('utf8').removeprefix('docs/public/')
        need(mode==b'100644' and stage==b'0' and name not in entries,name+" conflicting ZIP index")
        need(flag in (b'H',b'S') and re.fullmatch(rb'[a-f0-9]{40}',oid),name+" unexpected ZIP index state")
        entries[name]=IndexedZip(oid.decode('ascii'),flag==b'S')
    return entries


def inspect(name,expected,book,wheels,index=None):
    path=PUBLIC/name
    filename=path.name
    entry=None if index is None else index[name]
    if entry is not None:
        need(not path.is_symlink() and path.resolve()==path,name+" unexpected link in archive path")
    if entry is not None and not path.exists():
        need(entry.omitted,name+" is missing and not marked skip-worktree in the Git index")
        # Only an intentional omission may use the staged object, and only if available locally.
        raw=subprocess.check_output(['git','--no-replace-objects','cat-file','blob',entry.oid],
                                    cwd=ROOT,env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file'))
        need(sha(raw)==expected,name+" checksum changed")
        source,size=BytesIO(raw),len(raw)
    else:
        need(path.is_file(),name+" must be a regular file")
        need(file_sha(path,entry.oid if entry is not None else None)==expected,name+" checksum changed")
        source,size=path,path.stat().st_size
    with ZipFile(source) as z:
        members=z.namelist()
        paths=set(members)
        need(len(paths)==len(members),name+" has repeated paths")
        kind,start=policy(z,paths,filename,book)
        selected=set(start)
        for entry in paths:
            if PurePosixPath(entry).name in EXTRA:
                selected.add(entry)
        # The book licence contains a relative reference in every byte-identical copy,
        # including the copies renamed to .txt. Look for the neighbour in this directory.
        outside=[]
        for key in start:
            if sha(z.read(key))!=book:
                continue
            required=str(PurePosixPath(key).with_name(NOTICE.name))
            if required not in paths:
                outside.append(key)
        # Older packages stay in their own ledger. Some have since been enclosed
        # by a newer ZIP that carries the notice at the outer root.
        if filename in SOURCE_ONLY:
            need(REVIEWED_SOURCE_DIGESTS.get(filename)==expected and filename in TIPS,
                 filename+" review the package contents before reusing its note")
            for key in sorted(paths):
                if PurePosixPath(key).suffix.lower() not in {
                    ".txt",".md",".py",".json",".log",".jsonl",".csv",".html",".body",".xml",".yaml",".yml"}:
                    continue
                text=z.read(key).decode("utf8","replace")
                matches=[s for s in text.splitlines() if CC.search(s) or
                         re.search(r"(?i)creative.?commons|\bMIT Licen[cs]e\b|SPDX-License-Identifier",s)]
                if matches:
                    need(filename=="parallel-pairs.zip" and key==start[0] and
                         all("固定仓许可" in line and "datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/" in line for line in matches),key+" review mention")
        if filename==MULTI:
            data=json.loads(z.read("SHA256SUMS.json"))["files"]
            need(len(data)==len(paths)-1 and {x["file"] for x in data}==paths-{"SHA256SUMS.json"},filename)
            for r in data:
                file=z.read(r["file"])
                need(r["sha256"]==sha(file) and r["bytes"]==len(file),r["file"])
        inside=[]
        for key in sorted(paths):
            if key.lower().endswith((".whl",".zip",".tar.gz")):
                entry,files=embedded(key,z.read(key))
                inside.append(entry)
                if PurePosixPath(key).name==ASSISTANT:
                    wheels[filename]=(files,entry)
        regular=[item for item in z.infolist() if not item.is_dir()]
        return dict(path=name,sha256=expected,bytes=size,members=len(members),kind=kind,
                    files=len(regular),unpacked=sum(item.file_size for item in regular),
                    primary=start,also=sorted(selected-set(start)),supplement=outside,
                    evidence={s:sha(z.read(s)) for s in sorted(selected)},nested=inside)


def compare(wheels):
    need(wheels.keys()=={TEXT,MULTI},"changed package set")
    a,b=[wheels[n][0] for n in (TEXT,MULTI)]
    same=sorted(k for k in a.keys()&b.keys() if a[k]==b[k])
    different=sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])
    py=[k for k in a.keys()|b.keys() if k.endswith(".py")]
    need(all(k in same for k in py) and py,"review the changed Python sources")
    need(all(k in same for k in a.keys()|b.keys() if "/licenses/" in k),"changed licence files")
    need(wheels[TEXT][1]["sha256"]!=wheels[MULTI][1]["sha256"],"review filenames and guide")
    return dict(name=ASSISTANT,identical_members=len(same),identical_py=len(py),modified=different,
                only={TEXT:sorted(a.keys()-b.keys()),MULTI:sorted(b.keys()-a.keys())},
                packages={n:{k:v for k,v in row.items() if k in ("path","sha256","size")} for n,(_,row) in wheels.items()})


def generate(index=None):
    layout=json.loads(PLAN.read_bytes())
    history={r["path"]:r for r in layout["history"]}
    release={r["path"]:r for r in layout["release"]}
    files={}
    for line in CHECKS.read_text("utf8").splitlines():
        value,name=line.split("  ",1)
        need(re.fullmatch("[0-9a-f]{64}",value) and name not in files,name)
        files[name]=value
    full={p.relative_to(PUBLIC).as_posix() for p in (PUBLIC/"labs").rglob("*.zip")}
    if index is not None:
        need(full<=index.keys(),"untracked ZIPs found; check the index first")
        full=set(index)
    need(full==files.keys()|history.keys() and not files.keys()&history.keys(),"run npm run catalog first")
    need(len({PurePosixPath(k).name for k in files})==len(files),"same file name in more than one folder")
    need(release.keys()<=files.keys(),"release list and checksum table disagree")
    book=file_sha(LICENSE)
    need(b"](THIRD_PARTY_NOTICES.md)" in LICENSE.read_bytes(),"recheck reference in book licence")
    wheels={}
    rows=[]
    for name,value in sorted(files.items()):
        row=inspect(name,value,book,wheels,index)
        row["delivery"]="attachment" if name in release else "site"
        if name in release:
            need(all(release[name][k]==row[k] for k in ("sha256","bytes")),name)
        rows.append(row)
    old=[]
    for name,r in sorted(history.items()):
        row=inspect(name,r["sha256"],book,wheels,index)
        need(row["bytes"]==r["bytes"],name)
        old.append(row)
    for group,expected in (("mit",MIT),("text",set(IN_TEXT)),("source",set(SOURCE_ONLY))):
        need({PurePosixPath(r["path"]).name for r in rows if r["kind"]==group}==expected,group)
    editions=json.loads(VERSIONS.read_bytes())
    updates={e["path"]:e for e in editions}
    need(len(updates)==len(editions)==4 and updates.keys()<=release.keys(),"notice revisions")
    local=set()
    for row in rows:
        name=row["path"]
        filename=PurePosixPath(name).name
        need(not row["supplement"],name+" missing "+NOTICE.name)
        neighbours=set()
        for key in row["primary"]:
            if row["evidence"][key]!=book:
                continue
            member=str(PurePosixPath(key).with_name(NOTICE.name))
            neighbours.add(member)
            expected=LOCAL_NOTICES.get(filename,file_sha(NOTICE))
            need(row["evidence"].get(member)==expected,name+" review "+member)
            if filename in LOCAL_NOTICES:
                local.add(filename)
                row["local_notice"]=member
        if name in updates:
            entry=updates[name]
            need(entry["member"] in neighbours and row["sha256"]==entry["current"]
                 and row["bytes"]==entry["bytes"] and entry["previous"]!=entry["current"],name)
            row["before_notice"]=entry["previous"]
    apps=json.loads((ROOT/"docs/.vitepress/application-versions.json").read_bytes())
    browser={r["path"]:r for r in apps if "browserMember" in r}
    need(len(browser)==2 and {PurePosixPath(p).name for p in browser}=={TEXT,MULTI},"browser packages")
    found=set()
    for row in rows:
        name=row["path"]
        if name not in browser:
            continue
        entry=browser[name]
        member=entry["browserMember"]
        need(member in row["also"] and row["evidence"][member]==file_sha(TARGET/"browser-MIT.txt"),
             name+" browser code notice")
        need(entry["bytes"]==row["bytes"] and entry["current"]==row["sha256"]
             and re.fullmatch("[0-9a-f]{64}",entry["previous"]) and entry["previous"]!=row["sha256"],name)
        row["before_browser"]=entry["previous"]
        found.add(name)
    need(found==browser.keys(),"missing browser package")
    need(local==LOCAL_NOTICES.keys(),"lab-specific notices")
    old_by_hash={item["sha256"]:item for item in old}
    for outer in rows:
        for item in outer["nested"]:
            if item["sha256"] in old_by_hash:
                archived=old_by_hash[item["sha256"]]
                item["historical_path"]=archived["path"]
                if archived["supplement"]:
                    need(outer["evidence"].get(NOTICE.name)==file_sha(NOTICE),outer["path"])
                    item["outer_companion"]=NOTICE.name
    return dict(checksums=file_sha(CHECKS),plan=file_sha(PLAN),book=book,notice=file_sha(NOTICE),
                counts=Counter(r["kind"] for r in rows),active=rows,history=old,wheels=compare(wheels))


def present(report):
    out=["《零基础入门大模型》实验下载包来源与许可查找表","",
         "先按下载的 ZIP 文件名查找，再用完整 SHA-256 确认版本。路径以实验包解压处为起点。",
         "按教材现用 ZIP 列出。若改过文件名，可用摘要搜索。历史包请对照原版本。",
         "在四份补入来源说明的包里，实验内容不变，ZIP 多了 THIRD_PARTY_NOTICES.md，包内清单随之更新。",
         "匹配补入前的摘要时，可从资源页另存这份说明，放在解压后的 BOOK-LICENSE.txt 旁边。",
         "Lab96 和 Lab114 的安装包另附 browser-MIT.txt。旧包可从资源页另存，和安装文件放在一起。",
         "署名与改编说明以对应原件为准。许可写在何处和是否可以分发某个素材是两个问题。",
         "“全书声明”指随包文件与仓库的 LICENSE.md 逐字节一致。部分包另有各自的专门声明。",
         "“查来源记录”只列可追溯的说明或数据清单，不推断这些文件额外授予了什么许可。",
         "独立软件、模型、语料、图片和声音的使用条件要按各自来源核对。",
         "网站资源页可另存全书 LICENSE.md 和 THIRD_PARTY_NOTICES.md，供离线查阅。",
         "仓库 https://github.com/DocJlm/llm-from-zero",
         "全书 LICENSE.md SHA-256  "+report["book"],
         "来源与修改说明 SHA-256  "+report["notice"],"",
         "同名安装文件怎样区分","",
         ASSISTANT]
    for outer in (TEXT,MULTI):
        item=report["wheels"]["packages"][outer]
        out.extend(["  来自 "+outer,"  wheel SHA-256  "+item["sha256"]])
    out.extend(["两份 wheel 的文件名和版本号一样，网页资产有差异。分别解压，使用相应实验随包提供的那一份。","",
                "按 ZIP 文件名排序，共 "+str(len(report["active"]))+" 份"])
    for r in sorted(report["active"],key=lambda row:PurePosixPath(row["path"]).name):
        filename=PurePosixPath(r["path"]).name
        out.extend(["","◆ "+filename,"  ZIP SHA-256  "+r["sha256"],"  教材路径  "+r["path"],
                    "  "+LABELS[r["kind"]]+"  "+"、".join(r["primary"])])
        if r["also"]:
            out.extend("  另见  "+k for k in r["also"])
        if filename in TIPS:
            out.append("  "+TIPS[filename])
        if "before_browser" in r:
            out.append("  补入浏览器代码许可前的 SHA-256  "+r["before_browser"])
        if "local_notice" in r:
            out.append("  这里的 THIRD_PARTY_NOTICES.md 专门说明本实验的材料。请保留原件，勿用全书的同名文件覆盖。")
        if "before_notice" in r:
            out.append("  补入来源说明前的 SHA-256  "+r["before_notice"])
        for inner in r["nested"]:
            out.append("  内嵌文件  "+inner["path"])
            out.append("    成员 SHA-256  "+inner["sha256"])
            inner_names=[k for k in inner["notices"] if PurePosixPath(k).name in PRINCIPAL|{"NOTICE.md"} and ".dist-info/" not in k]
            if inner_names:
                out.append("    内部说明  "+"、".join(inner_names))
    # Standalone text/plain may not carry a charset. Browsers on a Chinese
    # locale otherwise decode this UTF-8 material as GBK. Never alter an original.
    return ("\n".join(out)+"\n").encode("utf-8-sig")


def size_index(report):
    # A nested ZIP is one ordinary member of its outer container.
    values={item["sha256"]:dict(download=item["bytes"],unpacked=item["unpacked"],files=item["files"])
            for item in report["active"]}
    need(len(values)==len(report["active"]), "duplicate ZIP digest")
    return ("{\n"+",\n".join('  "' + h + '": ' + json.dumps(row)
                             for h,row in sorted(values.items()))+"\n}\n").encode("ascii")


def archive_notes(report):
    # A copy of today's notice is appropriate only for these reviewed versions.
    # Revisit the historical comparison before changing any of the identities.
    records=[dict(path=item['path'],sha256=item['sha256'],member=key)
             for item in report['history'] for key in item['supplement']]
    payload=dict(book=report['book'],notice=report['notice'],archives=records)
    need(len(records)==9 and len({r['sha256'] for r in records})==9,'review archived licence neighbours')
    return (json.dumps(payload,ensure_ascii=False,indent=2)+'\n').encode()


def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument("--write",action="store_true")
    args.add_argument("--report",type=Path)
    args.add_argument("--git-archives",action="store_true",
                      help="use local Git objects for skip-worktree omissions and compare present ZIPs with the index")
    options=args.parse_args()
    report=generate(indexed_archives() if options.git_archives else None)
    archive_file=ROOT/'docs/.vitepress/archived-notices.json'
    need(archive_file.read_bytes()==archive_notes(report),
         'archived-notices.json differs. Verify the matching historical notice before editing it.')
    outputs={"experiment-packages.txt":present(report),"THIRD_PARTY_NOTICES.txt":NOTICE.read_bytes(),
             "BOOK-LICENSE.txt":LICENSE.read_bytes()}
    for name,raw in outputs.items():
        file=TARGET/name
        if options.write and (not file.exists() or file.read_bytes()!=raw):
            file.write_bytes(raw)
        need(file.read_bytes()==raw,name+" differs. Review the inputs, then run with --write.")
    size_file=ROOT/'docs/.vitepress/zip-sizes.json'
    sizes=size_index(report)
    if options.write and (not size_file.exists() or size_file.read_bytes()!=sizes):
        size_file.write_bytes(sizes)
    need(size_file.read_bytes()==sizes, "ZIP sizes changed. Review the inputs, then run with --write.")
    if options.report:
        report["size_index_sha256"]=sha(sizes)
        report.update(driver=file_sha(Path(__file__)),outputs={name:sha(raw) for name,raw in outputs.items()})
        options.report.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(len(report["active"]),report["counts"],"history",len(report["history"]))


if __name__=="__main__":
    main()
