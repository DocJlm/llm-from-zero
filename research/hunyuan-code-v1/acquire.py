from pathlib import Path
import json,hashlib,concurrent.futures,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-code-v1';old=R/'.references/hunyuan-intake-v1/large'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as r:b=r.read();status=r.status;final=r.url;mime=r.headers.get('Content-Type')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
if __name__=='__main__':
 github=json.loads((old/'github-head.json').read_bytes())['sha'];hf=json.loads((old/'hf-canonical-meta.json').read_bytes());siblings={r['rfilename'] for r in hf['siblings']};h=hf['sha']
 names=[f'{variant}/{name}' for variant in ['Hunyuan-A52B-Pretrain','Hunyuan-A52B-Instruct','Hunyuan-A52B-Instruct-FP8'] for name in ['hy.tiktoken','tokenization_hy.py','tokenizer_config.json','generation_config.json','modeling_hunyuan.py']];assert set(names)<=siblings
 targets=[('github/models/hy.tiktoken',f'https://raw.githubusercontent.com/Tencent-Hunyuan/Tencent-Hunyuan-Large/{github}/models/hy.tiktoken')]+[(f'hf/{name}',f'https://huggingface.co/tencent/Tencent-Hunyuan-Large/resolve/{h}/{name}') for name in names]
 targets += [('transformers-v4.41.2/cache_utils.py','https://raw.githubusercontent.com/huggingface/transformers/v4.41.2/src/transformers/cache_utils.py'),('transformers-v4.57.3/cache_explanation.md','https://raw.githubusercontent.com/huggingface/transformers/v4.57.3/docs/source/en/cache_explanation.md')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 (R/'research/manifests/hunyuan-code-v1.json').write_text(json.dumps({'date':'2026-10-23','github_commit':github,'hf_commit':h,'sources':rows,'weights_downloaded':False,'source_execution_during_acquisition':False},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 for row in rows:print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row},ensure_ascii=False))
