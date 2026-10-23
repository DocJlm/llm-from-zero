from acquire import batch,C,D
from urllib.parse import urlsplit
import json
targets=[];inventory=[]
for r in json.loads((D/'release-extraction.json').read_bytes()):
 for i,m in enumerate(r['media'],1):
  url=m.get('src','');suffix=urlsplit(url).path.rsplit('.',1)[-1].lower()
  if m['tag']=='img' and suffix in ['png','jpg','jpeg','webp']:
   rel=r['model']+f'/release-image-{i:02d}.'+suffix;targets.append((rel,url));inventory.append({'path':str(C.relative_to(C.parents[1])/rel).replace('\\','/'),'source':r['model']+'/release','url':url,'state':'selected_not_viewed'})
pins=json.loads((D/'pins-with-m31.json').read_bytes())
for rel in ['figures/benchmark.jpeg','figures/efficiency_gqa_vs_msa.png']:
 pin=next(x for x in pins if x['kind']=='HF' and x['folder']=='m3');targets.append(('m3/hf/'+rel,'https://huggingface.co/'+pin['repo']+'/resolve/'+pin['sha']+'/'+rel))
pin=next(x for x in pins if x['folder']=='m31')
for rel in ['README_zh.md','docs/README-minimax-m3.1-flash.md','dspark/config.json','dspark/model.safetensors.index.json']:
 targets.append(('m31/hf/'+rel,'https://huggingface.co/'+pin['repo']+'/resolve/'+pin['sha']+'/'+rel))
(D/'release-media-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n',encoding='utf8');batch(targets,'media-and-m31-doc-acquisition')
