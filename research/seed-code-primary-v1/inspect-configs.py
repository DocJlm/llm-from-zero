from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import json,hashlib,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-code-primary-v1/supplements'
a=json.loads((D/'supplement-acquisition.json').read_text('utf8'));out=[]
for m in a['models']:
    v=m['repo'].split('8B-')[1];t=json.loads((C/v/'tokenizer_config.json').read_text('utf8'))
    selected={k:val for k,val in t.items() if k!='added_tokens_decoder'}
    special={k:val for k,val in t['added_tokens_decoder'].items() if any(s in val['content'] for s in ['fim-','sentence','PAD','SEP','think'])}
    out.append({'variant':v,'revision':m['revision'],'config':json.loads((C/v/'config.json').read_text('utf8')),'tokenizer_selected':selected,'selected_added_tokens':special,'added_tokens_count':len(t['added_tokens_decoder'])})
base=a['models'][0];name='model.safetensors.index.json';assert name in base['files']
url=f"https://huggingface.co/{base['repo']}/resolve/{base['revision']}/{name}"
op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as r:b=r.read()
p=C/'Base'/name
with p.open('xb') as f:f.write(b)
idx=json.loads(b);layers=sorted({int(x) for k in idx['weight_map'] for x in re.findall(r'model\.layers\.(\d+)\.',k)})
record={'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'kind':'weight_name_index_only'}
obj={'models':out,'index':{'file':record,'metadata':idx['metadata'],'tensor_names':len(idx['weight_map']),'layer_indices':layers},'weights_downloaded':0,'claim':'configuration and index names only; not tensor bytes or model inference'}
(D/'config-inspection.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(obj,ensure_ascii=False,indent=2))
