from pathlib import Path
import json
from acquire import batch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1'
targets=[];pins=[]
for short,version in [('m21','M2.1'),('m25','M2.5'),('m27','M2.7')]:
 meta=json.loads((C/short/'hf-meta.json').read_bytes());sha=meta['sha'];pins.append({'model':version,'short':short,'HF_commit':sha,'modified':meta['lastModified'],'cardData_license':meta.get('cardData',{}).get('license')})
 for item in meta['siblings']:
  n=item['rfilename']
  if n in ['README.md','config.json','generation_config.json','configuration_minimax_m2.py','modeling_minimax_m2.py','chat_template.jinja','tokenizer_config.json','LICENSE','LICENSE-MODEL'] or n.startswith('docs/') and n.endswith('.md') or n.startswith('.eval_results/'):
   targets.append((short+'/hf/'+n,'https://huggingface.co/MiniMaxAI/MiniMax-'+version+'/resolve/'+sha+'/'+n))
(D/'pins.json').write_text(json.dumps(pins,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
batch(targets,'pinned-acquisition')
