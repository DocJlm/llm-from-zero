from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request,urllib.error
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m3-primary-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as r:
   data=r.read(8*1024*1024+1);status=r.status;final=r.url;mime=r.headers.get('Content-Type')
  assert len(data)<=8*1024*1024
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'mime':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'state_when_acquired':'not_read'}
 except urllib.error.HTTPError as e:return {'path':p.relative_to(R).as_posix(),'url':url,'status':e.code,'error':str(e),'state_when_acquired':'failed'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'failed'}
def batch(targets,label):
 assert not (D/(label+'.json')).exists()
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,targets))
 (D/(label+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps([{k:v for k,v in x.items() if k in ['path','status','bytes','error']} for x in rows],ensure_ascii=False));return rows
if __name__=='__main__':
 batch([('m3/release.html','https://www.minimax.io/blog/minimax-m3'),('m31/release.html','https://www.minimax.io/blog/minimax-m31f'),('m3/hf-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-M3'),('m3-mxfp8/hf-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-M3-MXFP8'),('m31/hf-author-search.json','https://huggingface.co/api/models?author=MiniMaxAI&search=M3.1&limit=100'),('m3/github-head.json','https://api.github.com/repos/MiniMax-AI/MiniMax-M3/commits/main'),('msa/github-head.json','https://api.github.com/repos/MiniMax-AI/MSA/commits/main'),('paper/abstract.html','https://arxiv.org/abs/2606.13392v2'),('paper/msa-v2.pdf','https://arxiv.org/pdf/2606.13392v2')],'initial-acquisition')
