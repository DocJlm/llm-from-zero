"""Acquire 1512 primary source snapshots; no reading-completion claim."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request
from html.parser import HTMLParser

class MainParser(HTMLParser):
    """Extract main text/links/images without executing page scripts."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active=False; self.skip=None; self.heading=False
        self.parts=[]; self.title=[]; self.images=[]; self.links=[]; self.link=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=="main":
            self.active=True
        if not self.active:
            return
        if tag in {"script","style"}:
            self.skip=tag
        if tag=="h1":
            self.heading=True
        if tag=="img":
            self.images.append({key:attrs.get(key) for key in ("src","alt","srcset")})
        if tag=="a" and "href" in attrs:
            self.link={"href":attrs["href"],"parts":[]}
    def handle_endtag(self,tag):
        if tag==self.skip:
            self.skip=None
        if tag=="h1":
            self.heading=False
        if tag=="a" and self.link:
            self.links.append({"href":self.link["href"],"text":" ".join(self.link["parts"])})
            self.link=None
        if tag=="main":
            self.active=False
    def handle_data(self,data):
        if self.active and not self.skip and data.strip():
            value=data.strip()
            self.parts.append(value)
            if self.heading:
                self.title.append(value)
            if self.link:
                self.link["parts"].append(value)

root = Path(__file__).resolve().parents[1]
base = root / ".references/application-task-state-sources"
target = root / "research/manifests/application-task-state-acquisition.json"
assert not target.exists()
sources = [
    ("long-running-harness", "https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents"),
    ("context-engineering", "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents"),
]
def acquire(item):
    name,url = item
    request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (book source verification)"})
    with urllib.request.urlopen(request,timeout=45) as response:
        raw=response.read(); final=response.url
    assert b"<html" in raw[:5000].lower()
    main=MainParser(); main.feed(raw.decode("utf-8"))
    assert main.title and len(main.parts)>30
    text="\n".join(main.parts)
    return name,raw,text,{"title":" ".join(main.title),"url":url,"resolved_url":final,
        "acquired_utc":datetime.now(timezone.utc).isoformat(),"images":main.images,"links":main.links,
        "reading_status":"acquired_not_yet_read"}
with ThreadPoolExecutor(max_workers=2) as pool:
    results=list(pool.map(acquire,sources))
base.mkdir(parents=True,exist_ok=True)
records=[]
for name,raw,text,item in results:
    identities=[]
    for suffix,content in [(".html",raw),(".main.txt",text.encode("utf-8"))]:
        path=base/(name+suffix)
        with path.open("xb") as stream:
            stream.write(content)
        identities.append({"path":path.relative_to(root).as_posix(),"bytes":len(content),
                           "sha256":hashlib.sha256(content).hexdigest()})
    item.update(files=identities,main_characters=len(text))
    records.append(item)
with target.open("xb") as stream:
    stream.write((json.dumps({"records":records,"scope":"Acquisition only; main body, diagrams and adopted code need separate actual reading records."},ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps([{"title":r["title"],"characters":r["main_characters"],"images":r["images"],"files":r["files"]} for r in records],ensure_ascii=False,indent=2))
