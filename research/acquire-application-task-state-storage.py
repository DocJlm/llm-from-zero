"""Freeze official storage documents for the next scoped reading pass."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from html.parser import HTMLParser
from pathlib import Path
import hashlib,json,urllib.request,sqlite3,sys

root=Path(__file__).resolve().parents[1]
base=root/".references/application-task-state-storage"
target=root/"research/manifests/application-task-state-storage-acquisition.json"
assert not target.exists()
sources=[
 ("sqlite-transaction","https://www.sqlite.org/lang_transaction.html"),
 ("sqlite-atomiccommit","https://www.sqlite.org/atomiccommit.html"),
 ("sqlite-pragma","https://www.sqlite.org/pragma.html"),
 ("python313-sqlite3","https://docs.python.org/3.13/library/sqlite3.html"),
]
class TextBody(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active=False;self.skip=None;self.parts=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="body":self.active=True
        if not self.active:return
        if tag in ("script","style"):self.skip=tag
        marker=a.get("id") or (a.get("name") if tag=="a" else None)
        if marker:self.parts.append("[[ANCHOR:"+marker+"]]")
    def handle_endtag(self,tag):
        if tag==self.skip:self.skip=None
        if tag=="body":self.active=False
    def handle_data(self,data):
        if self.active and not self.skip and data.strip():
            self.parts.append(data.strip())
def acquire(pair):
    name,url=pair
    request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (book primary contract research)"})
    with urllib.request.urlopen(request,timeout=45) as response:
        raw=response.read();resolved=response.url
    assert b"<html" in raw[:5000].lower()
    parser=TextBody();parser.feed(raw.decode("utf-8"))
    return name,raw,"\n".join(parser.parts).encode("utf-8"),resolved
with ThreadPoolExecutor(max_workers=4) as pool:
    rows=list(pool.map(acquire,sources))
base.mkdir(parents=True,exist_ok=True)
records=[]
for (name,raw,text,resolved),(_,url) in zip(rows,sources):
    identities=[]
    for suffix,data in [(".html",raw),(".body.txt",text)]:
        p=base/(name+suffix)
        with p.open("xb") as f:f.write(data)
        identities.append({"path":p.relative_to(root).as_posix(),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
    records.append({"url":url,"resolved_url":resolved,"files":identities,"reading_status":"acquired_for_scoped_reading",
                    "note":"Acquisition/anchor extraction is not a full-document read."})
value={"date":datetime.now(timezone.utc).isoformat(),"records":records,
       "observed_runtime":{"python":sys.version,"sqlite":sqlite3.sqlite_version},
       "runtime_note":"Read-only version import; no database opened or storage guarantees tested.",
       "next_scope":["Transaction control/error semantics","Rollback-mode atomic commit and environmental limits",
                     "journal_mode/synchronous and connection transaction controls actually selected for Lab94"],
       "execution":"No database writes, models, APIs, SDK installation or old lab reruns."}
with target.open("xb") as f:f.write((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"files":[r["files"][0] for r in records],"runtime":value["observed_runtime"],"reading":"pending"},ensure_ascii=False))
