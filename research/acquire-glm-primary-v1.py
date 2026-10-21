"""Acquire fixed primary evidence without importing or running upstream code."""
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[1];O=R/'research/glm-primary-intake-v1';O.mkdir(exist_ok=False)
C=R/'.references/glm-primary-intake-v1';C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/model-source-inbox.json','research/implementation-log.md']:
    p=O/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
def fetch(pair):
    name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=60) as response:
            raw=response.read();final=response.url;status=response.status
        p.write_bytes(raw)
        return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_state':'acquired_not_read'}
    except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading_state':'unavailable_not_read'}
tasks=[('glm2021-v2/paper.pdf','https://arxiv.org/pdf/2103.10360v2'),
       ('glm2021-head.json','https://api.github.com/repos/THUDM/GLM/commits/HEAD'),
       ('glm5-head.json','https://api.github.com/repos/zai-org/GLM-5/commits/HEAD'),
       ('glm5-author-models.json','https://huggingface.co/api/models?author=zai-org&search=GLM-5&limit=100')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:records=list(pool.map(fetch,tasks))
for repo,name,directory in [('THUDM/GLM','glm2021-head.json','glm2021'),('zai-org/GLM-5','glm5-head.json','glm5')]:
    p=C/name
    if p.exists():
        revision=json.loads(p.read_text(encoding='utf-8'))['sha']
        record=fetch((directory+'/README.md',f'https://raw.githubusercontent.com/{repo}/{revision}/README.md'))
        record.update(repository=repo,revision=revision);records.append(record)
pdf=C/'glm2021-v2/paper.pdf'
if pdf.exists():
    txt=pdf.with_name('layout.txt')
    result=subprocess.run([shutil.which('pdftotext'),'-layout','-enc','UTF-8',str(pdf),str(txt)],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    pages=txt.read_text(encoding='utf-8').split('\f')
    if not pages[-1].strip():pages.pop()
    page_rows=[]
    for i,page in enumerate(pages,1):
        p=pdf.with_name(f'page-{i:02}.txt');p.write_bytes(page.encode('utf-8'))
        page_rows.append({'page':i,'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading_state':'not_read'})
    info=subprocess.run([shutil.which('pdfinfo'),str(pdf)],capture_output=True,text=True)
    pdf.with_name('pdfinfo.txt').write_bytes(info.stdout.encode('utf-8'))
else:page_rows=[]
report={'date':'2026-10-21','parent_commit':'aaf7b9d74ce5ea78f0a1b088b8edf2ff8ff3afc6','sources':records,'paper_version':'2103.10360v2, 2022-03-17 revision of 2021 work','pages':page_rows,'models_downloaded':0,'upstream_code_executed':False}
(R/'research/manifests/glm-primary-intake-v1.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'sources':[{'url':v['url'],'status':v.get('status'),'bytes':v.get('bytes'),'error':v.get('error')} for v in records],'paper_pages':len(page_rows)},ensure_ascii=False))
