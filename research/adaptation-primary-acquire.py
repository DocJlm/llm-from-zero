"""Acquire fixed papers and render pages; acquisition alone is NOT reading."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
SPECS={"lora-v2":"2106.09685v2","qlora-v1":"2305.14314v1"}


def identity(p):
    return {"path":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,
            "sha256":hashlib.sha256(p.read_bytes()).hexdigest()}


def main(name):
    folder=ROOT/".references/adaptation-primary"/name
    folder.mkdir(parents=True,exist_ok=False)
    identifier=SPECS[name]
    for filename,url in [("source.pdf",f"https://arxiv.org/pdf/{identifier}"),
                         ("abstract.html",f"https://arxiv.org/abs/{identifier}")]:
        subprocess.run(["curl.exe","-L","--fail","-A","Mozilla/5.0",url,"-o",str(folder/filename)],check=True,capture_output=True)
    reader=PdfReader(folder/"source.pdf")
    document=pdfium.PdfDocument(str(folder/"source.pdf"))
    pages=[]
    for i,page in enumerate(reader.pages):
        text=folder/f"page-{i+1:03}.txt";text.write_text(page.extract_text(extraction_mode="layout"),encoding="utf-8")
        image=folder/f"page-{i+1:03}.png"
        rendered=document[i].render(scale=1.65)
        rendered.to_pil().save(image)
        pages.append({"page":i+1,"text":identity(text),"image":identity(image)})
    manifest={"date":"2026-09-20","url":f"https://arxiv.org/pdf/{identifier}",
              "version":identifier,"status":"acquired_not_read","page_count":len(pages),
              "pdf":identity(folder/"source.pdf"),"abstract":identity(folder/"abstract.html"),"pages":pages}
    out=ROOT/f"research/manifests/adaptation-primary-{name}.json"
    with out.open("x",encoding="utf-8") as file:json.dump(manifest,file,ensure_ascii=False,indent=2);file.write("\n")
    print(json.dumps({"paper":name,"pages":len(pages),"pdf":manifest["pdf"]},ensure_ascii=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("name",choices=SPECS);args=parser.parse_args();main(args.name)
