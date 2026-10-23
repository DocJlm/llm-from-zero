from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as r:
   data=r.read(4*1024*1024+1);status=r.status;final=r.url;mime=r.headers.get('Content-Type')
  assert len(data)<=4*1024*1024
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'mime':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'failed'}
def batch(targets,label):
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,targets))
 (D/(label+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps([{k:v for k,v in row.items() if k in ['path','status','bytes','error']} for row in rows],ensure_ascii=False));return rows
if __name__=='__main__':
 targets=[]
 for short,version,slug in [('m21','M2.1','minimax-m21'),('m25','M2.5','minimax-m25'),('m27','M2.7','minimax-m27-en')]:
  targets.extend([(short+'/release.html','https://www.minimax.io/news/'+slug),(short+'/hf-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-'+version)])
 batch(targets,'initial-acquisition')
