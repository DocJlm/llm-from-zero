from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];C=R/'.references/glm-next-primary-v1';M=R/'research/manifests/glm-next-primary-v1.json';rows=[]
def fetch(name,url):
 p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=45) as r:b=r.read();status=r.status
 p.write_bytes(b);rows.append({'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'});return b
t=json.loads(fetch('transformers/tag-object.json','https://api.github.com/repos/huggingface/transformers/git/tags/8dd07d885b605406df0ffe2614b106f099aa036e'));sha=t['object']['sha'];assert t['object']['type']=='commit'
directory=json.loads(fetch('transformers/model-directory.json',f'https://api.github.com/repos/huggingface/transformers/contents/src/transformers/models/glm_moe_dsa?ref={sha}'))
tasks=[(f'transformers/{x["name"]}',f'https://raw.githubusercontent.com/huggingface/transformers/{sha}/{x["path"]}') for x in directory if x['name'] in ['configuration_glm_moe_dsa.py','modeling_glm_moe_dsa.py']]
j=json.loads((C/'sglang/pr-26312.json').read_bytes());revision=j['head']['sha']
for f in ['python/sglang/srt/speculative/reject_sampling.py','test/registered/spec/eagle/test_eagle_reject_sampling.py']:
 tasks.append(('sglang/'+f.split('/')[-1],f'https://raw.githubusercontent.com/sgl-project/sglang/{revision}/{f}'))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda t:fetch(*t),tasks))
for f in json.loads((C/'sglang/pr-26312-files.json').read_bytes()):
 p=C/'sglang/patches'/f['filename'];p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f.get('patch','PATCH_ABSENT'),encoding='utf-8')
m=json.loads(M.read_bytes());m['sources']+=rows;m['implementation_revisions']={'transformers_v5.12.0_commit':sha,'sglang_pr26312_head':revision,'sglang_pr26312_merge':j['merge_commit_sha']};M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'revision':m['implementation_revisions'],'files':[{k:v for k,v in r.items() if k!='url'} for r in rows]},ensure_ascii=False))
