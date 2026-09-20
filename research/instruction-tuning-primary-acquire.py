"""Acquire two explicitly versioned primary PDFs; acquisition is not reading."""
from pathlib import Path
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/".references/instruction-tuning-primary"


def identity(path):
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":path.stat().st_size,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    records=[]
    for name,arxiv in (("instructgpt-v1","2203.02155v1"),("lima-v1","2305.11206v1")):
        folder=BASE/name
        folder.mkdir(parents=True,exist_ok=False)
        url=f"https://arxiv.org/pdf/{arxiv}"
        request=urllib.request.Request(url,headers={"User-Agent":"llm-from-zero-primary-research/1.0"})
        with urllib.request.urlopen(request,timeout=45) as response:
            data=response.read()
            resolved=response.geturl()
        assert data.startswith(b"%PDF")
        pdf=folder/f"{arxiv}.pdf"
        pdf.write_bytes(data)
        doc=PdfReader(pdf)
        rendered=pdfium.PdfDocument(pdf)
        pages=[]
        for i,page in enumerate(doc.pages,1):
            txt=folder/f"page-{i:03}.txt"
            png=folder/f"page-{i:03}.png"
            txt.write_text(page.extract_text(extraction_mode="layout"),encoding="utf-8")
            rendered[i-1].render(scale=1.6).to_pil().save(png)
            pages.append({"physical_page":i,"text":identity(txt),"image":identity(png)})
        records.append({"name":name,"arxiv_version":arxiv,"source_url":url,"resolved_url":resolved,"acquired_utc":datetime.now(timezone.utc).isoformat(),"pdf":identity(pdf),"page_count":len(doc.pages),"pages":pages,"reading_status":"acquired_only_not_yet_read"})
    target=ROOT/"research/manifests/instruction-tuning-primary-acquisition.json"
    with target.open("x",encoding="utf-8") as fp:
        json.dump({"papers":records,"scope":"Two fixed original PDFs with derived text and page renders. No model weights or external code execution."},fp,ensure_ascii=False,indent=2)
        fp.write("\n")
    print(json.dumps([{k:v for k,v in r.items() if k!="pages"} for r in records],ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
