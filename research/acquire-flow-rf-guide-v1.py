"""Acquire fixed RF/Guide texts and a pinned RF source tree; not reading credit."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import hashlib,json,subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-flow/rf-guide-v1'
MAN=ROOT/'research/manifests/multimodal-flow-rf-guide-v1.json'
assert not OUT.exists() and not MAN.exists()
OUT.mkdir(parents=True)
m={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'acquisition only, not full reading',
   'files':[],'derived':[],'failures':[],'papers':{},'complete':False,'model_runs':0,
   'preliminary_web_observation':'OpenReview RF PDF returned browser verification page; use public fixed arXiv v1 and retain version distinction',
   'weights_or_datasets_downloaded':0,'renderer':'PyMuPDF '+fitz.VersionBind}
def ident(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save():MAN.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
for name,url in [('rectified-flow-v1','https://arxiv.org/pdf/2209.03003v1'),('guide-v1','https://arxiv.org/pdf/2412.06264v1')]:
    p=OUT/(name+'.pdf')
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=60) as r:
            b=r.read(50000001);final=r.url
        assert b.startswith(b'%PDF') and len(b)<=50000000
        p.write_bytes(b);m['files'].append(dict(**ident(p),url=url,final_url=final,reading_state='acquired_not_read'));save()
        doc=fitz.open(p);folder=OUT/name;folder.mkdir()
        subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(p),str(folder/'all.txt')],check=True)
        texts=(folder/'all.txt').read_text(encoding='utf-8').split('\f');assert len(texts)==len(doc)+1 and not texts[-1].strip()
        rendered=[]
        for i,t in enumerate(texts[:-1],1):
            (folder/f'page-{i:02}.txt').write_bytes(t.encode())
            if name=='rectified-flow-v1' or i<=3:
                doc[i-1].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png');rendered.append(i)
        m['papers'][name]={'pages':len(doc),'rendered_pages':rendered,'reading_state':'not_read'}
        m['derived'] += [ident(q) for q in sorted(folder.iterdir())];save()
        print(json.dumps({'paper':name,'pages':len(doc),'bytes':len(b),'rendered':len(rendered),'read':False}),flush=True)
    except Exception as e:
        m['failures'].append({'name':name,'error':str(e)});save();raise
repo='gnobitab/RectifiedFlow';commit=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/commits/main']))
p=OUT/'rf-commit.json';p.write_bytes((json.dumps(commit,ensure_ascii=False,indent=2)+'\n').encode());m['derived'].append(ident(p))
tree=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/git/trees/{commit["sha"]}?recursive=1']));assert not tree.get('truncated')
p=OUT/'rf-tree.json';p.write_bytes((json.dumps(tree,ensure_ascii=False,indent=2)+'\n').encode());m['derived'].append(ident(p))
m.update(repository=repo,commit=commit['sha'],tree_entries=len(tree['tree']),complete=True,finished_at=datetime.now(timezone.utc).isoformat());save()
print(json.dumps({'commit':m['commit'],'paths':[r['path'] for r in tree['tree'] if r['type']=='blob' and (r['path'].count('/')<2 or '/configs/rectified_flow/cifar10' in r['path'])]}),flush=True)
