from pathlib import Path
import urllib.request,hashlib,json,concurrent.futures,gzip
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1'
def save(name,obj):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Encoding':'identity'}),timeout=45) as res:data=res.read(32*1024*1024+1);status=res.status;final=res.url;mime=res.headers.get('Content-Type')
  assert len(data)<=32*1024*1024;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
def batch(targets):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 for x in rows:print(json.dumps({k:x[k] for k in ['path','status','bytes','error'] if k in x},ensure_ascii=False),flush=True)
 return rows
def read(p):
 b=p.read_bytes();return json.loads(gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b)
if __name__=='__main__':
 repos={'vision':'Tencent-Hunyuan/HunyuanVision','ocr':'Tencent-Hunyuan/HunyuanOCR'};rows=batch([(key+'/head.json','https://api.github.com/repos/'+repo+'/commits/main') for key,repo in repos.items()]+[('hy2/original-wechat.html','https://mp.weixin.qq.com/s/bIZq1KOEVUJIrBRgHiyZkA')]);save('acquisition-heads.json',rows);identities={key:{'repo':repo,'sha':read(C/key/'head.json')['sha']} for key,repo in repos.items()}
 targets=[]
 for key,obj in identities.items():
  base='https://raw.githubusercontent.com/'+obj['repo']+'/'+obj['sha']+'/'
  targets += [(key+'/tree.json','https://api.github.com/repos/'+obj['repo']+'/git/trees/'+obj['sha']+'?recursive=1'),(key+'/README.md',base+'README.md')]
 rows+=batch(targets);save('acquisition-intake.json',{'identities':identities,'sources':rows,'weights_downloaded':False,'upstream_source_executed':False});print(identities)
