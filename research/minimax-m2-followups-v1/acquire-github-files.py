from pathlib import Path
import json
from acquire import batch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1';targets=[];pins=json.loads((D/'pins.json').read_bytes())
for pin in pins:
 name=pin['short'];head=json.loads((C/name/'github-head.json').read_bytes());tree=json.loads((C/name/'github-tree.json').read_bytes());pin.update(GitHub_commit=head['sha'],GitHub_commit_date=head['commit']['committer']['date'])
 for x in tree['tree']:
  if x['type']=='blob' and (x['path'].startswith('LICENSE') or x['path']=='README.md'):
   targets.append((name+'/github/'+x['path'],'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-'+pin['model']+'/'+head['sha']+'/'+x['path']))
(D/'pins-with-github.json').write_text(json.dumps(pins,ensure_ascii=False,indent=2)+'\n',encoding='utf8');batch(targets,'github-files-acquisition')
