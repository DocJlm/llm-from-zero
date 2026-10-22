from pathlib import Path
import json
from acquire import fetch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
g=json.loads((C/'github-head.json').read_bytes());h=json.loads((C/'hf-meta.json').read_bytes());sha=g['sha']
row=fetch(('github-tree.json',f'https://api.github.com/repos/MiniMax-AI/MiniMax-M2/git/trees/{sha}?recursive=1'));assert row.get('status')==200
tree=json.loads((C/'github-tree.json').read_bytes());assert not tree.get('truncated')
meta={'github':{'sha':sha,'date':g['commit']['committer']['date'],'tree':[x for x in tree['tree'] if x['type']=='blob']},'huggingface':{'sha':h['sha'],'lastModified':h['lastModified'],'files':[x['rfilename'] for x in h['siblings']]},'new_sources':[row]}
(D/'release-metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'github_sha':sha,'github_date':meta['github']['date'],'github_files':[x['path'] for x in meta['github']['tree']],'hf_sha':h['sha'],'hf_nonweights':[x for x in meta['huggingface']['files'] if not x.endswith('.safetensors') and not x.endswith('.safetensors.index.json')]},ensure_ascii=False))
