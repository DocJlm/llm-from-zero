from pathlib import Path
import json,hashlib,urllib.request,concurrent.futures,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-code-v1';P=R/'research/hunyuan-dense-a13b-intake-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as response:data=response.read(24*1024*1024+1);status=response.status;final=response.url
  assert len(data)<=24*1024*1024;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
if __name__=='__main__':
 targets=[];indexes=json.loads((P/'hf-model-index.json').read_bytes())+json.loads((P/'extra-hf-model-index.json').read_bytes())
 for row in indexes:
  names=row['other_sibling_names'];chosen=[n for n in names if n in ['tokenizer.json','hy.tiktoken','tokenization_hy.py','configuration_hunyuan.py','hunyuan.py','modeling_hunyuan.py']]
  for name in chosen:targets.append((row['id']+'/'+name,'https://huggingface.co/'+row['id']+'/resolve/'+row['revision']+'/'+name))
 for row in json.loads((P/'historical-selection.json').read_bytes()):targets.append(('historical/'+row['id']+'/hy.tiktoken','https://huggingface.co/'+row['id']+'/resolve/'+row['revision']+'/hy.tiktoken'))
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  rows=[]
  for row in pool.map(fetch,targets):rows.append(row);print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row}),flush=True)
 with (D/'acquisition.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
 print({'total':len(rows),'failures':sum('error' in x for x in rows),'weights':0},flush=True)
