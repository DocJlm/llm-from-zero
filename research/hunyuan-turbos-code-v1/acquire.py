from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures,difflib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-code-v1'
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-review/1.0'}),timeout=45) as response:data=response.read(8*1024*1024+1);status=response.status;final=response.url
  assert len(data)<=8*1024*1024;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':repr(e)}
head=fetch(('head.json','https://api.github.com/repos/state-spaces/mamba/commits/main'));put(D/'acquisition-head.json',head)
assert head.get('status')==200
commit=json.loads((C/'head.json').read_bytes())['sha']
paths=['README.md','LICENSE','setup.py','mamba_ssm/__init__.py','mamba_ssm/modules/mamba2.py','mamba_ssm/modules/mamba2_simple.py','mamba_ssm/modules/ssd_minimal.py','mamba_ssm/ops/triton/layernorm_gated.py','mamba_ssm/ops/triton/ssd_combined.py','mamba_ssm/ops/triton/ssd_chunk_scan.py','mamba_ssm/ops/triton/selective_state_update.py','mamba_ssm/utils/generation.py']
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,[(p,'https://raw.githubusercontent.com/state-spaces/mamba/'+commit+'/'+p) for p in paths]))
put(D/'acquisition.json',{'commit':commit,'sources':rows})
old=R/'.references/selective-state/repos/mamba/8ffd905c91d207f5c0cc84fc2a2fb748655094f0';diff=[]
for p in paths:
 if not (C/p).exists():continue
 a=(old/p).read_text(encoding='utf8').splitlines() if (old/p).exists() else []
 b=(C/p).read_text(encoding='utf8').splitlines()
 out=C/'diffs'/(p+'.diff');out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text('\n'.join(difflib.unified_diff(a,b,fromfile='v2.2.2/'+p,tofile=commit+'/'+p,lineterm=''))+'\n',encoding='utf8')
 diff.append({'path':p,'old_lines':len(a),'current_lines':len(b),'text_equal':a==b,'diff_lines':len(out.read_text(encoding='utf8').splitlines()),'diff_path':out.relative_to(R).as_posix()})
put(D/'version-map.json',diff);print(json.dumps({'commit':commit,'fetched':len(rows),'failed':[x for x in rows if 'error'in x],'mapping':diff},indent=2))
