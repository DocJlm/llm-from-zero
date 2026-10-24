from pathlib import Path
import urllib.request,urllib.parse,hashlib,json,concurrent.futures,gzip,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-primary-v1'
def save(name,obj):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Encoding':'identity'}),timeout=45) as res:data=res.read(20*1024*1024+1);status=res.status;final=res.url;mime=res.headers.get('Content-Type')
  assert len(data)<=20*1024*1024;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
def batch(targets):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 for x in rows:print(json.dumps({k:x[k] for k in ['path','status','bytes','error'] if k in x},ensure_ascii=False),flush=True)
 return rows
if __name__=='__main__':
 repo='Tencent-Hunyuan/Hy4-preview';names=['Hy4-preview','Hy4-preview-FP8'];rows=batch([('git/head.json','https://api.github.com/repos/'+repo+'/commits/main')]+[('hf/'+n+'/metadata.json','https://huggingface.co/api/models/tencent/'+n) for n in names]);save('acquisition-heads.json',rows);head=json.loads((C/'git/head.json').read_bytes())['sha']
 targets=[('git/tree.json','https://api.github.com/repos/'+repo+'/git/trees/'+head+'?recursive=1')]+[('git/'+f,'https://raw.githubusercontent.com/'+repo+'/'+head+'/'+f) for f in ['README.md','README_CN.md','LICENSE']]+[('official/hy4-page.html','https://hy.tencent.com/research/hy4-preview')]
 for n in names:
  obj=json.loads((C/'hf'/n/'metadata.json').read_bytes());files={x['rfilename'] for x in obj['siblings']}
  for f in ['config.json','generation_config.json','README.md','tokenizer_config.json','special_tokens_map.json','chat_template.jinja','LICENSE']:
   if f in files:targets.append(('hf/'+n+'/'+f,'https://huggingface.co/tencent/'+n+'/resolve/'+obj['sha']+'/'+urllib.parse.quote(f)))
 rows+=batch(targets);save('acquisition-primary.json',{'repo':repo,'revision':head,'previous_registered_revision':'509799be8cc7bfeb63353e7322b2daddf7f73a28','sources':rows,'weights_downloaded':False,'source_executed':False})
 url='https://api.hunyuan.tencent.com/api/blog/publicList';payload={'pageNum':1,'pageSize':50,'renderType':0};req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Language':'zh','X-Source':'web'},method='POST')
 with urllib.request.urlopen(req,timeout=45) as res:data=res.read(8*1024*1024+1);status=res.status
 assert len(data)<=8*1024*1024
 if data.startswith(b'\x1f\x8b'):data=gzip.decompress(data)
 obj=json.loads(data);p=C/'official/public-list.json';p.write_bytes(data);save('public-list-query.json',{'url':url,'method':'POST','purpose':'Read-only public article reader endpoint; no authenticated access or challenge bypass','request':payload,'status':status,'path':p.relative_to(R).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'metadata only at acquisition'})
 entries=[]
 for x in obj['data']['list']:
  if x.get('customUrl')!='hy4-preview':continue
  p=C/'official/hy4-content.md';p.write_text(x['content'],encoding='utf8',newline='\n');urls=[]
  def url_ref(m):
   url=m[0]
   if url not in urls:urls.append(url)
   return '[URL-'+str(urls.index(url)+1)+']'
  readable=re.sub(r'https?://[^\s"<>\)]+',url_ref,x['content']);(C/'official/hy4-content.readable.txt').write_text(readable,encoding='utf8',newline='\n');(C/'official/hy4-content.links.json').write_text(json.dumps(urls,ensure_ascii=False,indent=2)+'\n',encoding='utf8');entries.append({k:x.get(k) for k in ['id','title','author','displayPublishTime','publicAt','updatedAt','publishedAt','publishVersionId']}|{'url':'https://hy.tencent.com/research/hy4-preview','content_path':p.relative_to(R).as_posix(),'content_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading':'not_yet_read'})
 save('official-article-index.json',entries);assert len(entries)==1;print({'revision':head,'official_articles':len(entries)})
