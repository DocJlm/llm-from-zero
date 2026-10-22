"""Fetch fixed public primary sources; reading is recorded separately."""
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/indexcache-primary-v1';D=R/'research/glm-next-formal-v1'
C.mkdir(parents=True,exist_ok=True);D.mkdir(parents=True,exist_ok=True)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/glm-next-primary-v1/model-candidate.md','research/glm-next-primary-v1/paper-candidate.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copyfile(R/name,p)
tasks=[('abstract.html','https://arxiv.org/abs/2603.12201v1'),('paper.pdf','https://arxiv.org/pdf/2603.12201v1'),('paper.html','https://arxiv.org/html/2603.12201v1')]
def fetch(t):
 name,url=t;p=C/name;assert not p.exists()
 with urllib.request.urlopen(url,timeout=45) as r:b=r.read();status=r.status;final=r.url
 p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,tasks))
cmd=[shutil.which('pdftotext'),'-layout','-enc','UTF-8',str(C/'paper.pdf'),str(C/'layout-utf8.txt')]
p=subprocess.run(cmd,capture_output=True);(C/'pdftotext.stdout.bin').write_bytes(p.stdout);(C/'pdftotext.stderr.bin').write_bytes(p.stderr);assert p.returncode==0
pages=(C/'layout-utf8.txt').read_text(encoding='utf-8').split('\f');pages=pages[:-1] if not pages[-1].strip() else pages
for i,t in enumerate(pages,1):(C/f'page-{i:02d}.txt').write_bytes(t.encode())
m={'date':'2026-10-22','parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'sources':rows,'extraction_command':cmd,'extraction_exit_code':p.returncode,'pages':len(pages),'upstream_execution':False,'read_status':'not_read'}
(R/'research/manifests/indexcache-primary-v1.json').write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'pages':len(pages),'sources':rows},ensure_ascii=False))
