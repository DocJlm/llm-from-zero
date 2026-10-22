from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1';mf=R/'research/manifests/minimax-m1-primary-v1.json';m=json.loads(mf.read_bytes());rev=m['fixed_revisions']['github']
targets=[('github/figures/TextBench.png',f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-M1/{rev}/figures/TextBench.png'),('vllm-pr19592.json','https://api.github.com/repos/vllm-project/vllm/pulls/19592'),('vllm-pr19592-files.json','https://api.github.com/repos/vllm-project/vllm/pulls/19592/files')]
for name,url in targets:
 p=C/name;assert not p.exists()
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);m['sources'].append({'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'})
mf.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8');pr=json.loads((C/'vllm-pr19592.json').read_bytes());files=json.loads((C/'vllm-pr19592-files.json').read_bytes());print(json.dumps({'title':pr['title'],'merged_at':pr['merged_at'],'merge_commit_sha':pr['merge_commit_sha'],'body':pr['body'],'files':[{k:x.get(k) for k in ['filename','status','changes','patch']} for x in files]},ensure_ascii=False))
