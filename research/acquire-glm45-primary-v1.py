"""Cache immutable GLM-4.5 primary sources. Acquiring and indexing are not reading."""
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[1];O=R/'research/glm45-primary-v1';C=R/'.references/glm45-primary-v1'
O.mkdir(exist_ok=False);C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=O/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest();target=R/'research/manifests/glm45-primary-v1.json'
m={'date':'2026-10-22','parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip(),'paper_version':'2508.06471v1, 2025-08-08','sources':[],'repositories':[],'pages':[],'model_weights_downloaded':0,'upstream_code_executed':False}
assert m['parent_commit']=='d0924022c1e74751e20e3dcaa36aa80386c0601d'
def save():target.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def fetch(pair):
    name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=60) as response:raw=response.read();final=response.url;status=response.status
        p.write_bytes(raw);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(raw),'sha256':sha(raw),'state_when_acquired':'not_read'}
    except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'unavailable_not_read'}
tasks=[('paper-v1/paper.pdf','https://arxiv.org/pdf/2508.06471v1'),('paper-v1/abstract.html','https://arxiv.org/abs/2508.06471v1'),
 ('GLM-4.5/head.json','https://api.github.com/repos/zai-org/GLM-4.5/commits/HEAD'),('glm45-blog.html','https://z.ai/blog/glm-4.5'),
 ('glm-v-abstract-v6.html','https://arxiv.org/abs/2507.01006v6')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for row in pool.map(fetch,tasks):m['sources'].append(row);save()
h=json.loads((C/'GLM-4.5/head.json').read_bytes());rev=h['sha'];m['repositories'].append({'repository':'zai-org/GLM-4.5','revision':rev,'date':h['commit']['committer']['date'],'reading_scope':'head SHA/date only'})
tasks=[('GLM-4.5/tree.json',f'https://api.github.com/repos/zai-org/GLM-4.5/git/trees/{rev}?recursive=1')]+[(f'GLM-4.5/{name}',f'https://raw.githubusercontent.com/zai-org/GLM-4.5/{rev}/{name}') for name in ['README.md','LICENSE']]
save()
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for row in pool.map(fetch,tasks):m['sources'].append(row);save()
pdf=C/'paper-v1/paper.pdf';assert pdf.read_bytes().startswith(b'%PDF')
for tool,args in [('pdfinfo',[str(pdf)]),('pdftotext',['-layout','-enc','UTF-8',str(pdf),str(pdf.with_name('layout.txt'))])]:
    binary=shutil.which(tool);assert binary,tool
    result=subprocess.run([binary,*args],capture_output=True)
    pdf.with_name(tool+'.stdout.bin').write_bytes(result.stdout);pdf.with_name(tool+'.stderr.bin').write_bytes(result.stderr)
    m.setdefault('extraction',[]).append({'tool':binary,'exit_code':result.returncode,'stdout_bytes':len(result.stdout),'stderr_bytes':len(result.stderr)});save();assert result.returncode==0
pages=pdf.with_name('layout.txt').read_text(encoding='utf-8').split('\f')
if not pages[-1].strip():pages.pop()
for i,page in enumerate(pages,1):
    p=pdf.with_name(f'page-{i:02}.txt');p.write_bytes(page.encode('utf-8'));m['pages'].append({'page':i,'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'reading_status':'not_read'})
save();print(json.dumps({'pages':len(pages),'repositories':m['repositories'],'acquisitions':len(m['sources']),'errors':[x for x in m['sources'] if 'error' in x]},ensure_ascii=False))
