"""Acquire evaluation definitions and implementation snapshots without metric/model execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,urllib.request
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-image-diffusion/evaluation-v1'
REPOS={
 'ttur':('bioinf-jku/TTUR','ec6561000644ef798b4a358846b1aee481332045',['README.md','LICENSE','fid.py']),
 'clean':('GaParmar/clean-fid','e88c4d6269a4bbf04c04deeb578475b57719acee',['LICENSE','setup.py','cleanfid/fid.py','cleanfid/resize.py','cleanfid/features.py','cleanfid/inception_torchscript.py','cleanfid/downloads_helper.py','cleanfid/utils.py','cleanfid/wrappers.py'])}
PAPERS={
 'ttur':('https://papers.neurips.cc/paper_files/paper/2017/file/8a1d694707eb0fefe65871369074926d-Paper.pdf',30000000),
 'clean':('https://arxiv.org/pdf/2104.11222v3',30000000),
 'bias':('https://arxiv.org/pdf/1911.07023v3',15000000)}

def main():
    assert not OUT.exists();OUT.mkdir(parents=True)
    manifest={'date':datetime.now(timezone.utc).isoformat(),'scope':'Acquisition and rendering only; reading scope recorded separately','files':[],'derived':[],'paper_pages':{},'code_commits':{k:v[1] for k,v in REPOS.items()},'completed':False,'weights_datasets_or_metric_execution':False,
              'web_access_notes':'CVF HTML pages returned403 in web tool; author arXiv versioned sources used. NeurIPS formal paper used for TTUR; supplemental not requested.'}
    target=ROOT/'research/manifests/multimodal-image-diffusion-evaluation-v1.json'
    def save():target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    items=[(name+'.pdf',url,limit) for name,(url,limit) in PAPERS.items()]
    items += [('clean-publication.html','https://arxiv.org/abs/2104.11222v3',200000),('bias-publication.html','https://arxiv.org/abs/1911.07023v3',200000),('ttur-publication.html','https://papers.neurips.cc/paper_files/paper/2017/hash/8a1d694707eb0fefe65871369074926d-Abstract.html',200000)]
    for label,(repo,rev,files) in REPOS.items():
        items += [(label+'/commit.json',f'https://api.github.com/repos/{repo}/commits/{rev}',1500000),(label+'/tree.json',f'https://api.github.com/repos/{repo}/git/trees/{rev}?recursive=1',1500000)]
        items += [(label+'/code/'+p,f'https://raw.githubusercontent.com/{repo}/{rev}/{p}',1000000) for p in files]
    save()
    try:
        for name,url,limit in items:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'}),timeout=45) as r:b=r.read(limit+1);effective=r.url
            assert len(b)<=limit
            if name.endswith('.pdf'):assert b.startswith(b'%PDF-')
            p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            manifest['files'].append({'path':p.relative_to(ROOT).as_posix(),'url':url,'effective_url':effective,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state':'not_read_at_acquisition'})
            save();print(json.dumps({'acquired':name,'bytes':len(b)}),flush=True)
        verified=0
        for label,(_,_,files) in REPOS.items():
            tree=json.loads((OUT/label/'tree.json').read_text(encoding='utf-8'));assert not tree.get('truncated');by={x['path']:x for x in tree['tree'] if x['type']=='blob'}
            for name in files:
                b=(OUT/label/'code'/name).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==by[name]['sha'];verified+=1
        for name in PAPERS:
            folder=OUT/name/'paper';folder.mkdir(parents=True)
            subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(OUT/(name+'.pdf')),str(folder/'all.txt')],check=True)
            doc=fitz.open(OUT/(name+'.pdf'));texts=(folder/'all.txt').read_text(encoding='utf-8').split('\f');assert len(texts)==len(doc)+1 and not texts[-1].strip()
            for i,page in enumerate(doc,1):
                (folder/f'page-{i:02}.txt').write_text(texts[i-1],encoding='utf-8')
                page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
            for p in sorted(folder.iterdir()):
                b=p.read_bytes();manifest['derived'].append({'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
            manifest['paper_pages'][name]=len(doc);save();print(json.dumps({'rendered':name,'pages':len(doc)}),flush=True)
        manifest.update(code_blob_hashes_checked=verified,completed=True);save()
        print(json.dumps({'source_files':len(manifest['files']),'source_bytes':sum(x['bytes'] for x in manifest['files']),'derived_files':len(manifest['derived']),'pages':manifest['paper_pages']}))
    except Exception as e:
        manifest['failure']={'type':type(e).__name__,'message':str(e)};save();raise

if __name__=='__main__':main()
