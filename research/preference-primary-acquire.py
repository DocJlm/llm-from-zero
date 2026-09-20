"""Acquire a fixed DPO v3 PDF and render every page; acquisition is not reading."""
import hashlib
import json
import urllib.request
from pathlib import Path

from pypdf import PdfReader
import pypdfium2

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/".references/preference-primary/dpo-v3"
DEST.mkdir(parents=True,exist_ok=False)
def fetch(url,name):
    request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 research-reading"})
    payload=urllib.request.urlopen(request,timeout=60).read()
    path=DEST/name
    with path.open("xb") as out:out.write(payload)
    return path
def record(path):
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":path.stat().st_size,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
abstract=fetch("https://arxiv.org/abs/2305.18290v3","abstract.html")
pdf=fetch("https://arxiv.org/pdf/2305.18290v3","source.pdf")
assert pdf.read_bytes().startswith(b"%PDF")
reader=PdfReader(pdf);renderer=pypdfium2.PdfDocument(str(pdf))
pages=[]
for index,page in enumerate(reader.pages):
    text=DEST/f"page-{index+1:03d}.txt"
    with text.open("x",encoding="utf-8",newline="\n") as handle:handle.write(page.extract_text(extraction_mode="layout"))
    image=DEST/f"page-{index+1:03d}.png"
    bitmap=renderer[index].render(scale=1.75)
    bitmap.to_pil().save(image)
    pages.append({"page":index+1,"text":record(text),"image":record(image)})
out={"date":"2026-09-20","version":"2305.18290v3","version_date":"2024-07-29",
     "url":"https://arxiv.org/pdf/2305.18290v3","status":"acquired_not_read","page_count":len(pages),
     "pdf":record(pdf),"abstract":record(abstract),"pages":pages}
manifest=ROOT/"research/manifests/preference-primary-dpo-v3.json"
with manifest.open("x",encoding="utf-8") as handle:json.dump(out,handle,ensure_ascii=False,indent=2)
print(json.dumps({"pages":len(pages),"pdf":out["pdf"],"manifest":manifest.relative_to(ROOT).as_posix()},ensure_ascii=False))
