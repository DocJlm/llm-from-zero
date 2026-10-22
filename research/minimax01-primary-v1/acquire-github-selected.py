from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
manifest=R/'research/manifests/minimax01-primary-v1.json';meta=json.loads(manifest.read_bytes());rev=meta['fixed_revisions']['github']
tree=json.loads((C/'github-tree.json').read_bytes());assert not tree.get('truncated')
selected=['LICENSE-CODE','LICENSE-MODEL','README.md','MiniMax-Text-01-Model-Card.md','MiniMax-VL-01-Model-Card.md',
 'docs/transformers_deployment_guide.md','docs/vllm_deployment_guide.md','evaluation/MR-NIAH/README.md','evaluation/MR-NIAH/score.py',
 'inference/minimax-text-01.py','inference/minimax-vl-01.py','inference/requirements.txt']
def get(name):
 url=f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-01/{rev}/{name}';p=C/'github'/name;assert not p.exists()
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status
 entry=next(x for x in tree['tree'] if x['path']==name);blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert blob==entry['sha']
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 return {'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob,'state_when_acquired':'not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(get,selected))
meta['sources']+=rows;manifest.write_bytes((json.dumps(meta,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({'selected_github_files':len(rows),'git_blob_sha1_all_match':True}))
