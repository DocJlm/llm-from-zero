import hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
base=ROOT/'.references/merging-primary/task-arithmetic-code'
base.mkdir(parents=True,exist_ok=True)
headers={'User-Agent':'llm-from-zero-source-research'}
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=30) as r:return r.read()
commit_raw=fetch('https://api.github.com/repos/mlfoundations/task_vectors/commits/main')
commit=json.loads(commit_raw);revision=commit['sha'];dest=base/revision;dest.mkdir(exist_ok=False)
(dest/'github-commit.json').write_bytes(commit_raw)
tree_raw=fetch(f'https://api.github.com/repos/mlfoundations/task_vectors/git/trees/{revision}?recursive=1')
(dest/'github-tree.json').write_bytes(tree_raw)
tree=json.loads(tree_raw);assert not tree.get('truncated')
records=[]
for row in tree['tree']:
    name=row['path']
    if row['type']!='blob' or not (name.endswith('.py') or name in ('README.md','environment.yml','LICENSE','LICENSE.md','LICENSE.txt')):continue
    assert row.get('size',0)<500000
    url=f'https://raw.githubusercontent.com/mlfoundations/task_vectors/{revision}/{name}'
    raw=fetch(url);path=dest/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    records.append({'path':path.relative_to(ROOT).as_posix(),'upstream_path':name,'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'status':'acquired_not_read'})
record={'status':'acquired_not_read','repo':'https://github.com/mlfoundations/task_vectors','revision':revision,'commit_date':commit['commit']['committer']['date'],'official_link_evidence':'paper2212.04089v3 physicalpage2 footnote2; repositoryREADME names same paper','files':records,'all_tree_entries':len(tree['tree']),'no_weights_or_data_downloaded':True}
out=ROOT/'research/manifests/task-arithmetic-primary-code-acquisition.json'
with out.open('x',encoding='utf-8') as stream:json.dump(record,stream,ensure_ascii=False,indent=2)
print(json.dumps({'revision':revision,'commit_date':record['commit_date'],'files':[x['upstream_path'] for x in records]},ensure_ascii=False))
