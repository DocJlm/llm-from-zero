from pathlib import Path
import urllib.request,urllib.parse,hashlib,json,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-intake-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as response:data=response.read(20*1024*1024+1);status=response.status;final=response.url;mime=response.headers.get('Content-Type')
  assert len(data)<=20*1024*1024,'Reference exceeded20MiB';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
def batch(targets):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 for x in rows:print(json.dumps({k:x[k] for k in ['path','status','bytes','error'] if k in x},ensure_ascii=False),flush=True)
 return rows
def save(name,x):
 with (D/name).open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
if __name__=='__main__':
 repos=['Tencent-Hunyuan-7B-0124','Hunyuan-7B','Hunyuan-A13B'];rows=batch([(f'{repo}/head.json',f'https://api.github.com/repos/Tencent-Hunyuan/{repo}/commits/main') for repo in repos]);save('acquisition-heads.json',rows);assert all(x.get('status')==200 for x in rows)
 revisions={repo:json.loads((C/repo/'head.json').read_bytes())['sha'] for repo in repos}
 targets=[]
 for repo,h in revisions.items():
  targets += [(f'{repo}/tree.json',f'https://api.github.com/repos/Tencent-Hunyuan/{repo}/git/trees/{h}?recursive=1')]
  targets += [(f'{repo}/{name}',f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{h}/{name}') for name in ['README.md','README_CN.md']]
 targets += [('Hunyuan-A13B/report-github.pdf',f'https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan-A13B/{revisions["Hunyuan-A13B"]}/report/Hunyuan_A13B_Technical_Report.pdf'),('Hunyuan-A13B/arxiv-v1.html','https://arxiv.org/abs/2609.27284v1'),('Hunyuan-A13B/report-arxiv-v1.pdf','https://arxiv.org/pdf/2609.27284v1')]
 rows+=batch(targets);save('acquisition-primary.json',{'repositories':revisions,'sources':rows,'weights_downloaded':False,'code_executed':False})
 inventory={repo:[{'path':x['path'],'bytes':x.get('size'),'blob_sha':x['sha'],'type':x['type']} for x in json.loads((C/repo/'tree.json').read_bytes())['tree']] for repo in repos};save('repository-inventory.json',inventory)
 print(json.dumps({'revisions':revisions,'sources':len(rows),'failures':sum('error' in x for x in rows),'repository_entries':{k:len(v) for k,v in inventory.items()}},ensure_ascii=False))
