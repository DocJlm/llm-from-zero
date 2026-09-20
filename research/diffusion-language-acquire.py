"""Acquire fixed 911 references; no acquisition is marked as full reading."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import subprocess
import zipfile
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/diffusion-language'
PAPERS=[('llada-v3','2502.09992v3'),('dream-v1','2508.15487v1')]
REPOS=[('llada','ML-GSAI/LLaDA','9182493720ed723ef8031210d85959364e51cbe0'),
       ('dream','DreamLM/Dream','31f94a60d187e3fd481fee3bbc2c732eb94a879c')]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def acquire(url,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        result=subprocess.run(['curl.exe','-L','--fail','--max-time','45','-A','Mozilla/5.0',url],capture_output=True,check=True,timeout=50)
        with path.open('xb') as f:f.write(result.stdout)
    return path
def describe(path):return {'path':path.relative_to(ROOT).as_posix(),'bytes':path.stat().st_size,'sha256':digest(path),'reading_status':'not_read'}
def main():
    jobs=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name,version in PAPERS:
            folder=BASE/'papers'/name
            jobs.append(pool.submit(acquire,f'https://arxiv.org/pdf/{version}',folder/'source.pdf'))
            jobs.append(pool.submit(acquire,f'https://arxiv.org/abs/{version}',folder/'metadata.html'))
        for name,repo,commit in REPOS:
            jobs.append(pool.submit(acquire,f'https://codeload.github.com/{repo}/zip/{commit}',BASE/'repos'/f'{name}-{commit}.zip'))
        for job in jobs:job.result()
    rows=[]
    for name,version in PAPERS:
        folder=BASE/'papers'/name
        assert (folder/'source.pdf').read_bytes().startswith(b'%PDF-')
        pdf=PdfReader(folder/'source.pdf')
        rendered=pdfium.PdfDocument(folder/'source.pdf')
        pages=[]
        for i,p in enumerate(pdf.pages,1):
            txt=folder/f'page-{i:03d}.txt'
            png=folder/f'page-{i:03d}.png'
            if not txt.exists():txt.write_text(p.extract_text(extraction_mode='layout'),encoding='utf-8')
            if not png.exists():rendered[i-1].render(scale=1.6).to_pil().save(png)
            pages.append({'physical_page':i,'text':describe(txt),'image':describe(png)})
        rows.append({'name':name,'version':version,'pages':len(pages),'pdf':describe(folder/'source.pdf'),
            'metadata':describe(folder/'metadata.html'),'page_files':pages})
    repos=[]
    for name,repo,commit in REPOS:
        archive=BASE/'repos'/f'{name}-{commit}.zip'
        folder=BASE/'repos'/name/commit
        files=[]
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():
                if entry.is_dir():continue
                relative=Path(*Path(entry.filename).parts[1:])
                target=(folder/relative).resolve()
                assert target.is_relative_to(folder.resolve())
                target.parent.mkdir(parents=True,exist_ok=True)
                body=z.read(entry)
                if target.exists():assert target.read_bytes()==body
                else:
                    with target.open('xb') as f:f.write(body)
                files.append(describe(target))
        repos.append({'repo':repo,'commit':commit,'scope':'Current snapshot, not asserted to be exact original training run commit.',
                      'archive':describe(archive),'files':files})
    report={'date':'2026-09-20','status':'acquired_not_read','papers':rows,'repositories':repos,
        'scope':'Fixed downloads, extraction and rendering only. No model weights, data or code execution.'}
    with (ROOT/'research/manifests/diffusion-language-acquisition.json').open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print(json.dumps({'papers':[(r['name'],r['pages']) for r in rows], 'repositories':[(r['repo'],len(r['files'])) for r in repos]},ensure_ascii=False))
if __name__=='__main__':main()
