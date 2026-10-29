from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json,subprocess
import requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
assert not S.exists();S.mkdir(parents=True)
start={'date':'2026-10-29','parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip(),'goal_status':'active','previous_goal_turn':'progress','parallel_formal_build_session':39692,'scope':'Magistral fixed v1 report and original release; acquisition alone gives no full-read credit','maintenance_not_modified':True}
with (D/'start.json').open('x',encoding='utf8',newline='\n') as f:json.dump(start,f,ensure_ascii=False,indent=2);f.write('\n')
urls=[('magistral-v1.pdf','https://arxiv.org/pdf/2506.10910v1','report_unread'),('magistral-abs.html','https://arxiv.org/abs/2506.10910','version_history_metadata'),('magistral-blog.html','https://mistral.ai/news/magistral/','visible_body_previously_read_via_web_images_and_videos_unread')]
def get(item):
 name,url,state=item;session=requests.Session();session.trust_env=False;session.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
 response=session.get(url,timeout=60);response.raise_for_status();b=response.content
 if name.endswith('.pdf'):assert b.startswith(b'%PDF')
 p=S/name
 with p.open('xb') as f:f.write(b)
 return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':response.url,'status':response.status_code,'content_type':response.headers.get('Content-Type'),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state_at_acquisition':state}
with ThreadPoolExecutor(max_workers=3) as pool:
 for row in pool.map(get,urls):
  with (D/'acquired.jsonl').open('a',encoding='utf8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
  print(json.dumps({k:row[k] for k in ['path','status','bytes']}),flush=True)
pdf=S/'magistral-v1.pdf';txt=S/'magistral-v1.txt'
subprocess.run(['C:/Program Files/Git/mingw64/bin/pdftotext.exe','-enc','UTF-8','-layout',str(pdf),str(txt)],check=True)
pages=txt.read_text('utf8').split('\f')
if not pages[-1].strip():pages.pop()
out=S/'magistral-v1';out.mkdir()
for i,page in enumerate(pages,1):
 with (out/f'p{i:02d}.txt').open('x',encoding='utf8',newline='\n') as f:f.write(page)
summary={'PDF_pages':len(pages),'PDF_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'text_sha256':hashlib.sha256(txt.read_bytes()).hexdigest(),'reading_credit_from_download':0}
with (D/'acquisition-summary.json').open('x',encoding='utf8',newline='\n') as f:json.dump(summary,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(summary))
