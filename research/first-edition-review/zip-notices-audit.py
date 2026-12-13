"""Bind the public notice index to Git objects, the previous archive set and current browser downloads."""
from collections import Counter,defaultdict
from hashlib import sha1
from html import unescape
from http.client import HTTPConnection
from importlib import util
from io import BytesIO
from pathlib import Path
from urllib.parse import quote,unquote,urlsplit
from zipfile import ZipFile
import json
import re
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

source=ROOT/"scripts/experiment-notices.py"
spec=util.spec_from_file_location("notices",source)
notices=util.module_from_spec(spec)
spec.loader.exec_module(notices)
PUB=notices.PUBLIC
INVENTORY=HERE/"zip-notices-inventory.json"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def blob(file):
    obj=sha1(f"blob {file.stat().st_size}\0".encode())
    with file.open("rb") as stream:
        for part in iter(lambda:stream.read(1<<20),b""):
            obj.update(part)
    return obj.hexdigest()


def verify_files(report,head,old):
    # Hash actual files, not just the change list. Never extract ZIP members to the repository.
    raw=git("ls-tree","-r","-z",head+":docs/public")
    tracked={}
    for line in raw.split(b"\0"):
        if not line:
            continue
        entry,name=line.decode().split("\t",1)
        kind,typ,oid=entry.split(" ")
        assert kind in ("100644","100755") and typ=="blob"
        tracked[name]=oid
    original=read(HERE/"code-review-downloads.json")
    assert original["commit"]==old
    assert {r["path"]:(r["sha256"],r["bytes"],r["members"]) for r in report["active"]}=={
        r["path"]:(r["sha256"],r["bytes"],r["archive_members"]) for r in original["files"]}
    records=report["active"]+report["history"]
    indexed={r["path"] for r in records}
    assert indexed=={n for n in tracked if n.startswith("labs/") and n.lower().endswith(".zip")}
    assert not git("diff","--name-only",old,head,"--","docs/public/labs","scripts/pages-downloads.json")
    proof={}
    for p in sorted(indexed|{"notices/"+f for f in report["outputs"]}):
        assert blob(PUB/p)==tracked[p]
        proof[p]=tracked[p]
    recomputed=notices.generate()
    assert recomputed=={k:v for k,v in report.items() if k not in ("driver","outputs")}
    assert notices.present(recomputed)==(PUB/"notices/experiment-packages.txt").read_bytes()
    assert report["driver"]==digest(source)
    assert (PUB/"notices/BOOK-LICENSE.txt").read_bytes()==notices.LICENSE.read_bytes()
    assert (PUB/"notices/THIRD_PARTY_NOTICES.txt").read_bytes()==notices.NOTICE.read_bytes()
    for path,expected in report["outputs"].items():
        assert digest(PUB/"notices"/path)==expected
    inner=[entry for row in report["active"] for entry in row["nested"]]
    assert len(inner)==12 and sum(e["record_checked"] for e in inner)==3
    checked=[i for i in inner if i.get("outer_companion")]
    assert len(checked)==3 and all(i["outer_companion"]=="THIRD_PARTY_NOTICES.md" for i in checked)
    assert sum(len(r["supplement"]) for r in report["history"])==9
    return dict(zip_objects=len(indexed),public_blobs=proof,nested=len(inner),
                nested_licenses=sum(len(r["notices"]) for r in inner),
                archive_members=sum(r["members"] for r in report["active"]),
                old_members=sum(r["members"] for r in report["history"]),
                notice_entries=sum(len(r["evidence"]) for r in report["active"]))


def wheel_controls(report):
    rows=report["wheels"]["packages"]
    files={}
    for key,value in rows.items():
        outer,=[p for p in report["active"] if Path(p["path"]).name==key]
        with ZipFile(PUB/outer["path"]) as z:
            raw=z.read(value["path"])
        assert notices.sha(raw)==value["sha256"]
        files[key]=raw
    # Keep the embedded licence and RECORD intact but alter one other member in memory.
    # In a second test omit a member, then test an extra unlisted member.
    results=[]
    for outer,original in files.items():
        with ZipFile(BytesIO(original)) as wheel:
            data={name:wheel.read(name) for name in wheel.namelist()}
        candidate=next(k for k in data if k.endswith("web/index.html"))
        for label in ("changed","missing","extra"):
            altered=data.copy()
            if label=="changed":
                body=data[candidate]
                altered[candidate]=body[:-1]+bytes([body[-1]^1])
            elif label=="missing":
                del altered[candidate]
            else:
                altered["unrecorded.txt"]=b"new"
            buf=BytesIO()
            with ZipFile(buf,"w") as z:
                for k,payload in altered.items():
                    z.writestr(k,payload)
            try:
                notices.wheel(buf.getvalue())
            except ValueError as exc:
                results.append([outer,label,str(exc)])
            else:
                raise AssertionError("altered wheel passed")
        assert len(notices.wheel(original))==64
    assert len(results)==6
    return results


def older_text(work,old):
    # Only text-like local hrefs on the previous pair of full builds. No dynamic or external targets.
    catalog=json.loads(git("show",old+":docs/.vitepress/theme/data/catalog.json"))
    results={}
    for mode in ("normal","pages"):
        run=read(HERE/f"code-review-assets-{mode}.json")
        assert run["stamp"]==digest(work/(mode+"-preview.json")) and run["commit"]==old
        paths=defaultdict(list)
        for row in catalog:
            html=(work/mode/"zh-cn"/(row["slug"]+".html")).read_text("utf8")
            for ref in re.findall(r'<a\b[^>]*?\shref="([^"]+)"',html):
                url=urlsplit(unescape(ref))
                if url.netloc or not url.path.startswith("/llm-from-zero/"):
                    continue
                name=unquote(url.path.removeprefix("/llm-from-zero/"))
                if name.endswith((".txt",".md",".csv",".json",".jsonl",".py",".log")):
                    paths[name].append(row["id"])
        matches={}
        for key in sorted(paths):
            file=PUB/key
            if file.is_file():
                content=file.read_bytes()
                if not content.startswith(b"\xef\xbb\xbf") and re.search("[\u4e00-\u9fa5]",content.decode("utf8")):
                    matches[key]=dict(sha256=digest(file),pages=paths[key])
        conn=HTTPConnection("127.0.0.1",run["port"],timeout=30)
        try:
            for key,entry in matches.items():
                conn.request("GET","/llm-from-zero/"+quote(key),headers={"Accept-Encoding":"identity"})
                with conn.getresponse() as reply:
                    assert reply.status==200 and notices.sha(reply.read())==entry["sha256"]
                    entry["mime"]=reply.getheader("Content-Type")
                    if key.endswith(".txt"):
                        assert "charset=utf-8" in entry["mime"].lower()
        finally:
            conn.close()
        results[mode]=matches
    assert results["normal"]==results["pages"]
    return dict(commit=old,matched=results["normal"],types=Counter(v["mime"] for v in results["normal"].values()))


def ui(work,report,head):
    beforefile=HERE/"zip-notices-before.json"
    before=read(beforefile)
    assert digest(HERE/"zip-notices-before.js")==before["script"]
    assert len(before["visits"])==2
    raw=(notices.TARGET/"experiment-packages.txt").read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    assert git("show",before["commit"]+":docs/public/notices/experiment-packages.txt")==raw[3:]
    for row in before["visits"]:
        assert row["sha256"]==notices.sha(raw[3:]) and row["encoding"]=="GBK"
        assert row["ascii"] and not row["title"] and row["entries"]==0
    inputs=[beforefile]
    results={}
    changed={s.removeprefix("docs/") for s in git("diff","--name-only","50ef040e1",head,"--","docs/zh-cn").decode().splitlines()}
    assert len(changed)==7
    names={"experiment-packages.txt":"experiment-packages.txt","BOOK-LICENSE.txt":"LICENSE.md",
           "THIRD_PARTY_NOTICES.txt":"THIRD_PARTY_NOTICES.md"}
    for mode in ("normal","pages"):
        receipt=HERE/f"zip-notices-{mode}.json"
        inputs.append(receipt)
        row=read(receipt)
        assert row["commit"]==head and row["local_only"] and not row["uploaded"] and not row["full_site"]
        assert row["stamp"]==digest(work/f"notice-{mode}.json")
        assert set(row["building"]["html"])==changed
        assert not row["errors"] and all(digest(HERE/k)==v for k,v in row["files"].items())
        assert row["building"]["driver"]==digest(HERE/"zip-notices-preview.mjs")
        assert all(digest(work/mode/k.replace(".md",".html"))==v for k,v in row["building"]["html"].items())
        results[mode]=dict(ports=row["port"],visits=len(row["visits"]),keyboard_routes=0,saved=0,
                           outside_icon=len(row["text_document_origin_icon"]),old_pages=len(row["building"]["other"]))
        for visit in row["visits"]:
            assert visit["count"]==197 and visit["encoding"]=="UTF-8"
            assert len(visit["routes"])==len({p["path"] for p in visit["routes"]})==6
            assert digest(work/visit["screenshot"])==visit["image"]
            for file,name in names.items():
                saved=work/f"{mode}-{visit['width']}-{name}"
                assert digest(saved)==visit["hashes"][name]==report["outputs"][file]
            results[mode]["keyboard_routes"]+=len(visit["routes"])
            results[mode]["saved"]+=len(visit["saved"])
    log=(work/"test.log").read_text("utf8")
    status={key:int(n) for key,n in re.findall(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*$",log,re.M)}
    assert status==dict(tests=644,**{"pass":644},fail=0,cancelled=0,skipped=0,todo=0)
    return dict(receipts={p.name:digest(p) for p in inputs},before=before["commit"],test=status,
                test_sha256=digest(work/"test.log"),modes=results)


def run(work,previous):
    report=read(INVENTORY)
    head=read(work/"notice-normal.json")["commit"]
    old=read(HERE/"code-review-checked.json")["commit"]
    evidence=verify_files(report,head,old)
    cases=wheel_controls(report)
    browser=ui(work,report,head)
    updated=older_text(previous,old)
    return dict(commit=head,driver=digest(Path(__file__)),inventory=digest(INVENTORY),local_only=True,
                full_site=False,uploaded=False,identity=evidence,negative=cases,browser=browser,
                prior_cjk=updated,scope="Current preview is seven pages. Previous full preview checked separately for unmarked static Chinese text responses. No legal clearance or remote checks.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    report=run(Path(sys.argv[1]),Path(sys.argv[2]))
    write(HERE/"zip-notices-audit.json",report)
    print(report["browser"]["modes"],report["identity"]["zip_objects"],len(report["negative"]),report["prior_cjk"]["types"])
