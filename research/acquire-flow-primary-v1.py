"""Acquire the fixed FM paper and a source tree. Acquisition is not reading."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import hashlib
import json
import subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-flow/primary-v1'
MAN=ROOT/'research/manifests/multimodal-flow-primary-v1.json'
assert not OUT.exists() and not MAN.exists()
OUT.mkdir(parents=True)
m={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'acquisition/rendering only; no reading credit',
   'files':[],'derived':[],'failures':[],'complete':False,'model_runs':0,'weights_or_datasets_downloaded':0,
   'preliminary_web_observations':['arXiv abstract fixes2210.02747v2 at2023-02-08',
       'web PDF reader rejected25147129-byte PDF as too large; retrieve same public arXiv PDF locally',
       'OpenReview forum/PDF returned browser verification page; not used as paper text']}
def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save():MAN.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def acquire(name,url):
    p=OUT/name;assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True)
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=60) as response:
            b=response.read(40000001);final=response.url
        assert len(b)<=40000000
        p.write_bytes(b);m['files'].append(dict(**identity(p),url=url,final_url=final,reading_state='acquired_not_read'));save()
        print(json.dumps({'file':name,'bytes':len(b)}),flush=True);return p
    except Exception as e:
        m['failures'].append(dict(name=name,url=url,error=str(e)));save();raise
pdf=acquire('flow-matching-v2.pdf','https://arxiv.org/pdf/2210.02747v2')
assert pdf.read_bytes().startswith(b'%PDF')
folder=OUT/'paper';folder.mkdir()
doc=fitz.open(pdf);m['paper_pages']=len(doc)
subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(pdf),str(folder/'all.txt')],check=True)
pages=(folder/'all.txt').read_text(encoding='utf-8').split('\f')
assert len(pages)==len(doc)+1 and not pages[-1].strip()
for n,(page,t) in enumerate(zip(doc,pages),1):
    (folder/f'page-{n:02}.txt').write_bytes(t.encode('utf-8'))
    page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{n:02}.png')
m['derived']=[identity(p) for p in sorted(folder.iterdir())];save()
print(json.dumps({'paper_pages':len(doc),'read':False}),flush=True)
repo='facebookresearch/flow_matching'
commit=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/commits/main']))
commit_path=OUT/'commit.json';commit_path.write_bytes((json.dumps(commit,ensure_ascii=False,indent=2)+'\n').encode())
m['repository']=repo;m['commit']=commit['sha'];m['derived'].append(identity(commit_path));save()
tree=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/git/trees/{commit["sha"]}?recursive=1']))
assert not tree.get('truncated')
p=OUT/'tree.json';p.write_bytes((json.dumps(tree,ensure_ascii=False,indent=2)+'\n').encode())
m['derived'].append(identity(p));m['tree_entries']=len(tree['tree']);m['complete']=True
m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps({'commit':m['commit'],'tree_entries':m['tree_entries'],'candidate_source_paths':[r['path'] for r in tree['tree'] if r['type']=='blob' and (r['path'].startswith('flow_matching/path/') or r['path'].startswith('flow_matching/solver/') or r['path'].startswith('examples/2d') or r['path'] in ['README.md','LICENSE','setup.py','environment.yml'])]}),flush=True)
