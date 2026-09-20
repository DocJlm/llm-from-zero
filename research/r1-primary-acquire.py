"""Acquire official R1 sources and extract per-page reading copies. Not a reading claim."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import urllib.request
import urllib.error
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/".references/r1-primary"
MANIFEST=ROOT/"research/manifests/r1-primary-acquisition.json"
SOURCES=[
 ("arxiv-current.html","https://arxiv.org/abs/2501.12948"),
 ("arxiv-v2.html","https://arxiv.org/abs/2501.12948v2"),
 ("arxiv-v2.pdf","https://arxiv.org/pdf/2501.12948v2"),
 ("arxiv-v1.pdf","https://arxiv.org/pdf/2501.12948v1"),
 ("nature-article.html","https://www.nature.com/articles/s41586-025-09422-z"),
 ("github-repo.html","https://github.com/deepseek-ai/DeepSeek-R1"),
]

def identity(path):
 b=path.read_bytes();return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def main():
 BASE.mkdir(parents=True,exist_ok=True)
 if MANIFEST.exists():raise FileExistsError(MANIFEST)
 rows=[]
 for filename,url in SOURCES:
  path=BASE/filename
  if path.exists():raise FileExistsError(path)
  row={"url":url,"attempted_utc":datetime.now(timezone.utc).isoformat(),"reading_state":"not_yet_read"}
  try:
   req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (R1 scholarly source verification)"})
   with urllib.request.urlopen(req,timeout=45) as response:
    data=response.read();row.update({"final_url":response.url,"content_type":response.headers.get("Content-Type"),"status":response.status})
   path.write_bytes(data);row.update(identity(path))
   if filename.endswith(".pdf"):
    if not data.startswith(b"%PDF"):raise ValueError("Non-PDF response")
    reader=PdfReader(path);doc=pdfium.PdfDocument(path);out=BASE/filename.removesuffix(".pdf");out.mkdir()
    pages=[]
    for i,page in enumerate(reader.pages):
     txt=out/f"page-{i+1:03d}.txt";png=out/f"page-{i+1:03d}.png"
     txt.write_text(page.extract_text(extraction_mode="plain") or "",encoding="utf-8")
     rendered=doc[i].render(scale=1.6);pil=rendered.to_pil();pil.save(png);pil.close();rendered.close()
     pages.append({"physical_page":i+1,"text":identity(txt),"image":identity(png),"reading_state":"unread"})
    doc.close();row.update({"page_count":len(reader.pages),"pages":pages})
  except Exception as exc:row["error"]=repr(exc)
  rows.append(row)
  print(json.dumps({k:v for k,v in row.items() if k!="pages"},ensure_ascii=False),flush=True)
 MANIFEST.write_text(json.dumps({"created_utc":datetime.now(timezone.utc).isoformat(),"selected_latest_version":"v2, requires official metadata confirmation","records":rows,"reading_notice":"Acquisition/extraction/rendering is not reading; ledgers will record actual inspected pages."},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":main()
