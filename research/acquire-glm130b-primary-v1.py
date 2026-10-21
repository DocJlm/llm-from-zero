"""Cache fixed primary sources, retaining HTTP identities before PDF extraction."""
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-primary-v1';O.mkdir(exist_ok=False)
C=R/'.references/glm130b-primary-v1';C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/model-source-inbox.json','research/implementation-log.md','research/first-edition-remaining-20261021.md']:
    p=O/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
manifest={'date':'2026-10-21','parent_commit':'6868c8e4c209f7fb3e630a1b4d05e2abdbda1394','sources':[],'paper_version':'2210.02414v2, revised 2023-10-25','pages':[],'models_downloaded':0,'upstream_code_executed':False}
target=R/'research/manifests/glm130b-primary-v1.json'
def save():target.write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def fetch(pair):
    name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=60) as response:raw=response.read();final=response.url;status=response.status
        p.write_bytes(raw)
        return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(raw),'sha256':sha(raw),'reading_state':'acquired_not_read'}
    except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading_state':'unavailable_not_read'}
tasks=[('paper-v2/paper.pdf','https://arxiv.org/pdf/2210.02414v2'),('paper-v2/abstract.html','https://arxiv.org/abs/2210.02414v2'),('repository-head.json','https://api.github.com/repos/zai-org/GLM-130B/commits/HEAD')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for record in pool.map(fetch,tasks):manifest['sources'].append(record);save()
head=json.loads((C/'repository-head.json').read_text(encoding='utf-8'));revision=head['sha'];manifest['repository']='zai-org/GLM-130B';manifest['revision']=revision;manifest['revision_date']=head['commit']['committer']['date'];save()
tasks=[('repository-tree.json',f'https://api.github.com/repos/zai-org/GLM-130B/git/trees/{revision}?recursive=1'),('repo/README.md',f'https://raw.githubusercontent.com/zai-org/GLM-130B/{revision}/README.md')]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    for record in pool.map(fetch,tasks):manifest['sources'].append(record);save()
pdf=C/'paper-v2/paper.pdf'
for tool,args,name in [('pdfinfo',[str(pdf)],'pdfinfo'),('pdftotext',['-layout','-enc','UTF-8',str(pdf),str(pdf.with_name('layout.txt'))],'pdftotext')]:
    r=subprocess.run([shutil.which(tool),*args],capture_output=True)
    pdf.with_name(name+'.stdout.bin').write_bytes(r.stdout);pdf.with_name(name+'.stderr.bin').write_bytes(r.stderr)
    manifest.setdefault('extraction',[]).append({'tool':tool,'exit_code':r.returncode,'stdout_bytes':len(r.stdout),'stderr_bytes':len(r.stderr)})
    save();assert r.returncode==0,(tool,r.returncode)
pages=pdf.with_name('layout.txt').read_text(encoding='utf-8').split('\f')
if not pages[-1].strip():pages.pop()
for i,page in enumerate(pages,1):
    p=pdf.with_name(f'page-{i:02}.txt');p.write_bytes(page.encode('utf-8'));manifest['pages'].append({'page':i,'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'reading_state':'not_read'})
save();print(json.dumps({'pages':len(pages),'revision':revision,'revision_date':manifest['revision_date'],'acquisitions':len(manifest['sources']),'errors':[x for x in manifest['sources'] if 'error' in x]},ensure_ascii=False))
