from pathlib import Path
import urllib.request,hashlib,json,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-code-v1'
def put(name,v):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-reading/1.0','Accept-Encoding':'identity'}),timeout=60) as res:data=res.read(32*1024*1024+1);status=res.status;mime=res.headers.get('Content-Type')
  assert len(data)<=32*1024*1024;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
def batch(targets):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 for x in rows:print(json.dumps({k:x[k] for k in ['path','status','bytes','error'] if k in x},ensure_ascii=False),flush=True)
 return rows
if __name__=='__main__':
 repos={'transformers':('huggingface/transformers','v5.6.0'),'vllm':('vllm-project/vllm','main')}
 rows=batch([(n+'/head.json','https://api.github.com/repos/'+repo+'/commits/'+ref) for n,(repo,ref) in repos.items()]);put('acquisition-heads.json',rows)
 heads={n:json.loads((C/n/'head.json').read_bytes())['sha'] for n in repos if (C/n/'head.json').exists()}
 targets=[(n+'/tree.json','https://api.github.com/repos/'+repos[n][0]+'/git/trees/'+h+'?recursive=1') for n,h in heads.items()]
 hf={'Hy3-preview':'549c2b3a0fd5b9a6c6059a9935bf0d59ab69d75a','Hy3-preview-Base':'54a62bb00a50195423bffb6b55e91aa28b6a8ce2','Hy3':'a960ebc3da325ba167f069f76c41eb62c9280d22','Hy3-FP8':'ecc1d8e194e093f33177f2f0ef7ce8f397b2d68b'}
 for n,h in hf.items():
  targets.extend([(f'hf/{n}/{f}',f'https://huggingface.co/tencent/{n}/resolve/{h}/{f}') for f in ['tokenizer.json','model.safetensors.index.json']])
 targets.append(('hf/Hy3-preview-Base/generate_config.json',f'https://huggingface.co/tencent/Hy3-preview-Base/resolve/{hf["Hy3-preview-Base"]}/generate_config.json'))
 rows+=batch(targets)
 put('acquisition-inventory.json',{'repositories':{n:{'repo':repos[n][0],'ref':repos[n][1],'revision':h} for n,h in heads.items()},'hf':hf,'sources':rows,'weights_downloaded':False,'source_executed':False})
 for n in heads:
  tree=json.loads((C/n/'tree.json').read_bytes());assert not tree.get('truncated')
  print(n,json.dumps([x['path'] for x in tree['tree'] if any(z in x['path'].lower() for z in ['hy_v3','hyv3','hunyuan_v3'])],ensure_ascii=False))
