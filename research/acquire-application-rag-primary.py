"""Acquire pinned original RAG paper; acquisition is not a reading claim."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/".references/application-rag-sources"
BASE.mkdir(parents=True,exist_ok=True)
def fetch(pair):
    name,url=pair
    result={"url":url,"attempted_utc":datetime.now(timezone.utc).isoformat(),"reading_status":"not_read"}
    try:
        target=BASE/name
        assert not target.exists()
        request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 book-source-research"})
        with urllib.request.urlopen(request,timeout=45) as response:
            raw=response.read(16*1024*1024+1)
            assert len(raw)<=16*1024*1024
            result.update(http_status=response.status,final_url=response.url,content_type=response.headers.get("Content-Type"))
        if name.endswith(".pdf"): assert raw.startswith(b"%PDF")
        with target.open("xb") as f: f.write(raw)
        result.update(status="downloaded_not_read",path=target.relative_to(ROOT).as_posix(),
                      bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    except Exception as exc:
        result.update(status="failed",error=type(exc).__name__+": "+str(exc))
    return result
with ThreadPoolExecutor(max_workers=2) as pool:
    rows=list(pool.map(fetch,[("rag-2005.11401v4.pdf","https://arxiv.org/pdf/2005.11401v4"),
                              ("rag-2005.11401v4.html","https://arxiv.org/abs/2005.11401v4")]))
with (BASE/"acquisition-v1.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"date":"2026-10-06","sources":rows,"scope":"Acquisition only; no reading or execution claim."},f,ensure_ascii=False,indent=2)
    f.write("\n")
print(json.dumps(rows,ensure_ascii=False,indent=2))
