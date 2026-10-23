from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urljoin
import json,re
from acquire import batch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1'
targets=[];inventory=[];pins={x['short']:x for x in json.loads((D/'pins.json').read_bytes())}
for row in json.loads((D/'release-extraction.json').read_bytes()):
 name=row['model']
 for i,media in enumerate(row['media'],1):
  src=media.get('src','');url=parse_qs(urlsplit(src).query).get('url',[urljoin('https://www.minimax.io',src)])[0];suffix=Path(urlsplit(url).path).suffix
  selected=media['tag']=='img' and suffix.lower() in ['.png','.jpg','.jpeg','.webp'] and (name!='m21' or i in [1,3,10,11,12,13,14])
  item={'model':name,'source':'release','index':i,'url':url,'tag':media['tag'],'selected_static':selected,'scope':'selected static technical/promo image' if selected else 'logo/playbutton or demonstration media;not adopted as model benchmark evidence;not viewed'}
  if selected:
   path=name+f'/release-image-{i:02d}'+suffix;targets.append((path,url));item['path']=(C/path).relative_to(R).as_posix()
  inventory.append(item)
for name in ['m21','m25','m27']:
 text=(C/name/'hf/README.md').read_text(encoding='utf8')
 for rel in sorted(set(re.findall(r'src="(figures/[^\"]+)"',text))):
  selected=Path(rel).suffix.lower()!='.gif';url='https://huggingface.co/MiniMaxAI/MiniMax-'+pins[name]['model']+'/resolve/'+pins[name]['HF_commit']+'/'+rel
  item={'model':name,'source':'HFREADME','url':url,'relative':rel,'selected_static':selected,'scope':'referenced static figure' if selected else 'animated demo not watched'}
  if selected:
   path=name+'/hf/'+rel;targets.append((path,url));item['path']=(C/path).relative_to(R).as_posix()
  inventory.append(item)
 head=json.loads((C/name/'github-head.json').read_bytes());targets.append((name+'/github-tree.json','https://api.github.com/repos/MiniMax-AI/MiniMax-'+pins[name]['model']+'/git/trees/'+head['sha']+'?recursive=1'))
(D/'media-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
batch(targets,'media-tree-acquisition')
