"""Fetch GenEval primary paper and adopted author evaluation code, no models/images."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import hashlib
import json
import subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-latent-image/evaluation-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-evaluation-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m=dict(started_at=datetime.now(timezone.utc).isoformat(),files=[],derived=[],repositories=[],page_counts={},failures=[],
       complete=False,reading_claim=False,model_weights_or_image_datasets_downloaded=False,prompt_metadata_downloaded=True)


def ident(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def save():MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


def fetch(rel,url,blob=None):
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=60) as response:
            b=response.read(50000001);final=response.url;mime=response.headers.get('Content-Type')
        assert len(b)<=50000000
        if blob:assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blob['sha']
        p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        row=dict(**ident(p),url=url,final_url=final,mime=mime,reading_status='acquired_not_read')
        if blob:row['git_blob_sha1']=blob['sha']
        m['files'].append(row);save();return p
    except Exception as exc:
        m['failures'].append(dict(path=rel,url=url,error=repr(exc)));save();raise


fetch('geneval.html','https://papers.neurips.cc/paper_files/paper/2023/hash/a3bf71c7c63f0c3bcb7ff67c67b1e7b1-Abstract-Datasets_and_Benchmarks.html')
p=fetch('geneval.pdf','https://proceedings.neurips.cc/paper_files/paper/2023/file/a3bf71c7c63f0c3bcb7ff67c67b1e7b1-Paper-Datasets_and_Benchmarks.pdf')
assert p.read_bytes().startswith(b'%PDF-')
doc=fitz.open(p);folder=OUT/'geneval';folder.mkdir()
subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(p),str(folder/'all.txt')],check=True)
pages=(folder/'all.txt').read_text(encoding='utf-8').split('\f')
assert len(pages)==len(doc)+1 and not pages[-1].strip()
for i,page in enumerate(doc,1):
    (folder/f'page-{i:02}.txt').write_bytes(pages[i-1].encode('utf-8'))
    page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
m['page_counts']['geneval']=len(doc);m['derived']=[ident(f) for f in sorted(folder.iterdir())];save()
print(json.dumps(dict(pdf_pages=len(doc),reading_claim=False)),flush=True)
repo='djghosh13/geneval';sha='af4902f24d3ca90ebbb446dd9891a59e0f82725f'
tree=json.loads(fetch('repo/tree.json',f'https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1').read_bytes())
assert not tree['truncated'];blobs={r['path']:r for r in tree['tree'] if r['type']=='blob'}
paths=['LICENSE','README.md','evaluation/evaluate_images.py','evaluation/summary_scores.py','prompts/create_prompts.py',
       'evaluation/object_names.txt','prompts/evaluation_metadata.jsonl','generation/diffusers_generate.py']
for rel in paths:fetch('repo/'+rel,f'https://raw.githubusercontent.com/{repo}/{sha}/{rel}',blobs[rel])
m['repositories'].append(dict(repository=repo,revision=sha,selected_paths=paths,whole_repository_read=False))
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(complete=True,files=len(m['files']),pages=m['page_counts'],reading_claim=False)))
