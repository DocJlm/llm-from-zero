"""Acquire guidance primary PDFs and selected author text/code, not checkpoints."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import hashlib
import json
import subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-latent-image/guidance-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-guidance-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m=dict(started_at=datetime.now(timezone.utc).isoformat(),files=[],derived=[],repositories=[],page_counts={},failures=[],complete=False,reading_claim=False,model_weights_or_datasets_downloaded=False)


def ident(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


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
    except Exception as exc:m['failures'].append(dict(path=rel,url=url,error=repr(exc)));save();raise


fetch('adm-neurips2021.html','https://proceedings.neurips.cc/paper/2021/hash/49ad23d1ec9fa4bd8d77d02681df5cfa-Abstract.html')
for name,suffix in [('adm-neurips2021','Paper'),('adm-neurips2021-supp','Supplemental')]:
    url=f'https://proceedings.neurips.cc/paper_files/paper/2021/file/49ad23d1ec9fa4bd8d77d02681df5cfa-{suffix}.pdf'
    p=fetch(name+'.pdf',url);assert p.read_bytes().startswith(b'%PDF-')
    doc=fitz.open(p);folder=OUT/name;folder.mkdir()
    subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(p),str(folder/'all.txt')],check=True)
    pages=(folder/'all.txt').read_text(encoding='utf-8').split('\f');assert len(pages)==len(doc)+1 and not pages[-1].strip()
    for i,page in enumerate(doc,1):
        (folder/f'page-{i:02}.txt').write_bytes(pages[i-1].encode('utf-8'))
        page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
    m['page_counts'][name]=len(doc);m['derived'] += [ident(f) for f in sorted(folder.iterdir())];save()
    print(json.dumps(dict(pdf=name,pages=len(doc),reading_claim=False)),flush=True)

repos=[
 ('guided','openai/guided-diffusion','22e0df8183507e13a7813f8d38d51b072ca1e67c',[
 'LICENSE','README.md','guided_diffusion/gaussian_diffusion.py','guided_diffusion/respace.py','guided_diffusion/script_util.py','scripts/classifier_sample.py','scripts/classifier_train.py']),
 ('ldm','CompVis/latent-diffusion','a506df5756472e2ebaf9078affdde2c4f1502cd4',[
 'ldm/models/diffusion/classifier.py','scripts/txt2img.py','scripts/inpaint.py','scripts/latent_imagenet_diffusion.ipynb'])]
for alias,repo,sha,paths in repos:
    if alias=='guided':
        b=subprocess.check_output(['gh','api',f'repos/{repo}/git/trees/{sha}?recursive=1']);p=OUT/alias/'tree.json';p.parent.mkdir(parents=True);p.write_bytes(b)
        tree_obj=json.loads(b);assert not tree_obj['truncated'];m['files'].append(dict(**ident(p),reading_status='metadata_only',url=f'https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1'))
    else:tree_obj=json.loads((ROOT/'.references/multimodal-latent-image/implementation-v1/ldm/tree.json').read_bytes())
    tree={r['path']:r for r in tree_obj['tree'] if r['type']=='blob'}
    for rel in paths:fetch(alias+'/'+rel,f'https://raw.githubusercontent.com/{repo}/{sha}/{rel}',tree[rel])
    m['repositories'].append(dict(repository=repo,revision=sha,selected_paths=paths,whole_repository_read=False));save()
    print(json.dumps(dict(repository=repo,files=len(paths),reading_claim=False)),flush=True)
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(complete=True,files=len(m['files']),pages=m['page_counts'],reading_claim=False)))
