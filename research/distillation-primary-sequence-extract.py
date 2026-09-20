"""ACL rotated body extraction repair; preserve the original layout-only derivatives."""
from hashlib import sha256
import json
from pathlib import Path
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/distillation-primary/sequence-level-acl2016'

def main():
    records=[]
    for n,page in enumerate(PdfReader(BASE/'source.pdf').pages,1):
        text=page.extract_text(extraction_mode='plain')
        assert len(text)>1000
        path=BASE/f'page-{n:03}-plain.txt'
        with path.open('x',encoding='utf-8') as handle:handle.write(text)
        body=path.read_bytes()
        records.append({'physical_page':n,'path':path.relative_to(ROOT).as_posix(),'bytes':len(body),'sha256':sha256(body).hexdigest()})
    out=ROOT/'research/manifests/distillation-primary-sequence-extraction.json'
    with out.open('x',encoding='utf-8') as handle:
        json.dump({'status':'extracted_only_not_read','reason':'pypdf layout excludes rotated body and yielded footer-only text. Plain extraction preserves body; figures/tables require PNG inspection. Original layout TXT retained.',
                   'files':records},handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(json.dumps({'pages':len(records),'body_bytes':[r['bytes'] for r in records]}))

if __name__=='__main__':main()
