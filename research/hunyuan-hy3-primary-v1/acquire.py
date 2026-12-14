from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reference_url_evidence import url_fields
import urllib.request,hashlib,json,concurrent.futures,gzip
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-primary-v1'
def save(name,obj):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Encoding':'identity'}),timeout=45) as res:data=res.read(20*1024*1024+1);status=res.status;final=res.url;mime=res.headers.get('Content-Type')
  assert len(data)<=20*1024*1024;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),**url_fields(url=url, final_url=final),'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),**url_fields(url=url),'error':type(e).__name__,'reading':'fetch_failed'}
def batch(targets):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 for x in rows:print(json.dumps({k:x[k] for k in ['path','status','bytes','error'] if k in x},ensure_ascii=False),flush=True)
 return rows
if __name__=='__main__':
 repos={n:'Tencent-Hunyuan/'+n for n in ['Hy3-preview','Hy3','Hy4-preview']}
 rows=batch([(n+'/head.json','https://api.github.com/repos/'+repo+'/commits/main') for n,repo in repos.items()]);save('acquisition-heads.json',rows)
 heads={n:json.loads((C/n/'head.json').read_bytes())['sha'] for n in repos if (C/n/'head.json').exists()};targets=[]
 for n,h in heads.items():
  targets.append((n+'/tree.json','https://api.github.com/repos/'+repos[n]+'/git/trees/'+h+'?recursive=1'))
  targets.extend([(n+'/'+file,'https://raw.githubusercontent.com/'+repos[n]+'/'+h+'/'+file) for file in ['README.md','README_CN.md','LICENSE']])
 targets += [('official/hy3-page.html','https://hy.tencent.com/research/hy3'),('official/hy2-wechat.html','https://mp.weixin.qq.com/s/bIZq1KOEVUJIrBRgHiyZkA')]
 rows+=batch(targets);save('acquisition-primary.json',{'repositories':{n:{'repo':repos[n],'revision':h} for n,h in heads.items()},'sources':rows,'weights_downloaded':False,'source_executed':False})
 url='https://api.hunyuan.tencent.com/api/blog/publicList';payload={'pageNum':1,'pageSize':50,'renderType':0};req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Language':'zh','X-Source':'web'},method='POST')
 with urllib.request.urlopen(req,timeout=45) as res:data=res.read(8*1024*1024+1);status=res.status
 assert len(data)<=8*1024*1024
 if data.startswith(b'\x1f\x8b'):data=gzip.decompress(data)
 obj=json.loads(data);p=C/'official/public-list.json';p.write_bytes(data)
 save('public-list-query.json',{'url':url,'method':'POST','purpose':'Read-only public blog reader endpoint already identified in official frontend','request':payload,'status':status,'path':p.relative_to(R).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'metadata only at acquisition'})
 print(json.dumps({'public_total':obj['data']['totalNum'],'entries':[{k:x.get(k) for k in ['id','title','author','url','urlName','createTime','updateTime']} for x in obj['data']['list']]},ensure_ascii=False),flush=True)
