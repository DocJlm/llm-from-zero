"""Extract fixed PDFs pagewise; render SBERT pages. Preparation is not reading."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from pypdf import PdfReader

root=Path(__file__).resolve().parents[1]
base=root/".references/application-dense-sources"
records=[]
for name in ["sbert-acl-2019","dpr-acl-2020"]:
    pdf=base/(name+".pdf")
    reader=PdfReader(pdf)
    text_dir=base/"pdf-text"/name
    text_dir.mkdir(parents=True,exist_ok=True)
    pages=[]
    for index,page in enumerate(reader.pages,1):
        target=text_dir/f"p{index:03}.txt"
        raw=(page.extract_text(extraction_mode="plain") or "").encode("utf-8")
        with target.open("xb") as stream:
            stream.write(raw)
        pages.append({"page":index,"path":target.relative_to(root).as_posix(),"bytes":len(raw),
                      "sha256":hashlib.sha256(raw).hexdigest()})
    records.append({"name":name,"pdf_pages":len(reader.pages),"text_pages":pages,"reading_status":"not_inferred_from_extraction"})
renderer=shutil.which("pdftoppm")
assert renderer,"Use the existing bundled Poppler; do not assume pdftotext exists"
render_dir=base/"rendered"
render_dir.mkdir(exist_ok=True)
completed=subprocess.run([renderer,"-r","140","-png",str(base/"sbert-acl-2019.pdf"),str(render_dir/"sbert")],
                         capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=55)
assert completed.returncode==0,completed.stderr
result={"pdfs":records,"renderer":renderer,"renderer_stderr":completed.stderr,
        "rendered_sbert_pages":len(list(render_dir.glob("sbert-*.png"))),"pages_personally_read":0}
with (base/"pdf-preparation-v1.json").open("xb") as stream:
    stream.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"pdf_pages":{row["name"]:row["pdf_pages"] for row in records},
                  "rendered_sbert_pages":result["rendered_sbert_pages"],
                  "scope":"Extraction/rendering only; no read status inferred"},ensure_ascii=False))
