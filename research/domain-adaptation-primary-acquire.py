"""Acquire pinned paper and official repository metadata. Downloading is not reading."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import urllib.request
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/domain-adaptation-primary'


def ident(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    BASE.mkdir(parents=True,exist_ok=True)
    folder=BASE/'dont-stop-acl2020';folder.mkdir()
    # The first arXiv v3 PDF request returned HTTP 406, before any bytes.
    # Select the paper's official ACL 2020 proceedings edition instead.
    url='https://aclanthology.org/2020.acl-main.740.pdf'
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'}),timeout=45) as r:
        body=r.read()
    assert body.startswith(b'%PDF')
    p=folder/'2020.acl-main.740.pdf';p.write_bytes(body)
    doc=PdfReader(p);render=pdfium.PdfDocument(p)
    pages=[]
    for n,page in enumerate(doc.pages,1):
        t=folder/f'page-{n:03}.txt';im=folder/f'page-{n:03}.png'
        t.write_text(page.extract_text(extraction_mode='layout'),encoding='utf-8')
        render[n-1].render(scale=1.7).to_pil().save(im)
        pages.append({'physical_page':n,'text':ident(t),'image':ident(im)})
    gitdir=BASE/'official/git-metadata';gitdir.parent.mkdir()
    subprocess.run(['git','clone','--depth=1','--filter=blob:none','--no-checkout','--single-branch',
                    'https://github.com/allenai/dont-stop-pretraining.git',str(gitdir)],check=True)
    sha=subprocess.check_output(['git','-C',str(gitdir),'rev-parse','HEAD'],text=True).strip()
    assert sha=='266269faca8645482eef2e710d916607ea2c71d2'
    tree=BASE/'official/tree.txt'
    tree.write_bytes(subprocess.check_output(['git','-C',str(gitdir),'ls-tree','-r','--full-tree',sha]))
    out={'acquired_utc':datetime.now(timezone.utc).isoformat(),'status':'acquired_only_not_yet_read',
         'paper':{'url':url,'edition':'ACL 2020 proceedings, DOI 10.18653/v1/2020.acl-main.740',
                  'related_arxiv':'2004.10964; latest v3 metadata read, v3 PDF returned HTTP406 and was not acquired',
                  'pdf':ident(p),'page_count':len(pages),'pages':pages},
         'repo':{'url':'https://github.com/allenai/dont-stop-pretraining','commit':sha,'tree':ident(tree)}}
    with (ROOT/'research/manifests/domain-adaptation-primary-acquisition.json').open('x',encoding='utf-8') as f:
        json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'pdf':ident(p),'pages':len(pages),'commit':sha},ensure_ascii=False))


if __name__=='__main__':main()
