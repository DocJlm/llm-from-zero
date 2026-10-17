"""Acquire fixed DDIM primary sources; extraction is not reading or execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,urllib.request
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-image-diffusion/ddim-v1'
REV='e8df66cf02e457719930748b5c26e37e3126dfdd'
CODE=['README.md','LICENSE','configs/cifar10.yml','functions/__init__.py','functions/denoising.py',
      'functions/losses.py','models/ema.py','runners/diffusion.py','main.py','datasets/__init__.py','functions/ckpt_util.py']

def main():
    assert not OUT.exists()
    OUT.mkdir(parents=True)
    manifest={'acquired_at':datetime.now(timezone.utc).isoformat(),'scope':'Acquisition/rendering only, not reading or model execution',
              'paper_version':'arXiv2010.02502v4, 2022-10-05; PDF labels ICLR2021','repository':'ermongroup/ddim','commit':REV,
              'web_access_notes':'OpenReview forum/pdf query URLs showed verification pages in web tool; use author arXiv v4 instead. GitHub API web tool failed, ordinary API read succeeded.',
              'weights_datasets_requested':False,'files':[],'derived':[],'completed':False}
    target=ROOT/'research/manifests/multimodal-image-diffusion-ddim-v1.json'
    def save():target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    items=[('paper-v4.pdf','https://arxiv.org/pdf/2010.02502v4',30000000),
           ('publication-v4.html','https://arxiv.org/abs/2010.02502v4',200000),
           ('commit.json','https://api.github.com/repos/ermongroup/ddim/commits/'+REV,1000000),
           ('tree.json','https://api.github.com/repos/ermongroup/ddim/git/trees/'+REV+'?recursive=1',1000000)]
    items += [('code/'+p,'https://raw.githubusercontent.com/ermongroup/ddim/'+REV+'/'+p,1000000) for p in CODE]
    save()
    try:
        for name,url,limit in items:
            req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'})
            with urllib.request.urlopen(req,timeout=45) as r:b=r.read(limit+1);effective=r.url
            assert len(b)<=limit
            if name.endswith('.pdf'):assert b.startswith(b'%PDF-')
            p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            manifest['files'].append({'path':p.relative_to(ROOT).as_posix(),'url':url,'effective_url':effective,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'reading_state':'not_read_at_acquisition'})
            save();print(json.dumps({'acquired':name,'bytes':len(b)}),flush=True)
        tree=json.loads((OUT/'tree.json').read_text(encoding='utf-8'));assert not tree.get('truncated')
        by_path={x['path']:x for x in tree['tree'] if x['type']=='blob'}
        for name in CODE:
            b=(OUT/'code'/name).read_bytes()
            assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==by_path[name]['sha']
        folder=OUT/'paper';folder.mkdir()
        subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(OUT/'paper-v4.pdf'),str(folder/'all.txt')],check=True)
        doc=fitz.open(OUT/'paper-v4.pdf');texts=(folder/'all.txt').read_text(encoding='utf-8').split('\f')
        assert len(texts)==len(doc)+1 and not texts[-1].strip()
        for i,page in enumerate(doc,1):
            (folder/f'page-{i:02}.txt').write_text(texts[i-1],encoding='utf-8')
            page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
        for p in sorted(folder.iterdir()):
            b=p.read_bytes();manifest['derived'].append({'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
        manifest.update(paper_pages=len(doc),code_git_blob_hashes_verified=len(CODE),completed=True);save()
        print(json.dumps({'files':len(manifest['files']),'bytes':sum(x['bytes'] for x in manifest['files']),'pages':len(doc),'derived':len(manifest['derived'])}))
    except Exception as e:
        manifest['failure']={'type':type(e).__name__,'message':str(e)};save();raise

if __name__=='__main__':main()
