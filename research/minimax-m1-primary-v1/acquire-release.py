from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1';mf=R/'research/manifests/minimax-m1-primary-v1.json';m=json.loads(mf.read_bytes());rev=m['fixed_revisions']['github']
def get(name,url):
 p=C/name;assert not p.exists()
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 return {'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
row=get('github-tree.json',f'https://api.github.com/repos/MiniMax-AI/MiniMax-M1/git/trees/{rev}?recursive=1');m['sources'].append(row)
tree=json.loads((C/'github-tree.json').read_bytes());assert not tree.get('truncated')
selected=[x['path'] for x in tree['tree'] if x['type']=='blob' and (x['path'] in ['README.md','LICENSE','config.json','configuration_minimax_m1.py','modeling_minimax_m1.py','main.py','MiniMax_M1_tech_report.pdf'] or x['path'].startswith('docs/'))]
targets=[('github/'+p,f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-M1/{rev}/{p}') for p in selected]
for version in ['40k','80k']:
 head=json.loads((C/f'hf-{version}-meta.json').read_bytes());names={x['rfilename'] for x in head['siblings']}
 for name in ['README.md','LICENSE','config.json','configuration_minimax_m1.py','modeling_minimax_m1.py','generation_config.json']:
  if name in names:targets.append((f'hf-{version}/'+name,f'https://huggingface.co/MiniMaxAI/MiniMax-M1-{version}/resolve/{head["sha"]}/{name}'))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(lambda x:get(*x),targets))
for row in rows:
 if '/github/' in row['path']:
  name=row['path'].split('/github/',1)[1];entry=next(x for x in tree['tree'] if x['path']==name);b=(R/row['path']).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert blob==entry['sha'];row['git_blob_sha1']=blob
m['sources']+=rows;mf.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'github_revision':rev,'github_selected':selected,'HF_selected':[x[0] for x in targets if not x[0].startswith('github/')],'sources_acquired':len(rows)},ensure_ascii=False))
