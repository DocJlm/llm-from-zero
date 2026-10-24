from pathlib import Path
import json,runpy,concurrent.futures
D=Path(__file__).resolve().parent;R=D.parents[1]
api=runpy.run_path(str(D/'acquire.py'))
ids=json.loads((R/'research/hunyuan-image-primary-v1/acquisition-intake.json').read_bytes())['identities']
items={'dit':['hydit/modules/norm_layers.py','hydit/modules/poolers.py'],'image21':['hyimage/common/format_prompt.py','hyimage/models/hunyuan/modules/embed_layers.py','hyimage/models/hunyuan/modules/flash_attn_no_pad.py','hyimage/models/model_zoo.py']}
tasks=[(key,path,ids[key]['repo'],ids[key]['sha']) for key,paths in items.items() for path in paths]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(api['fetch'],tasks))
api['save']('acquisition-followups.json',{'sources':rows,'reason':'Close concrete pooling, glyph formatting, actual patch projection and unpadding dependencies.','reading':'downloaded_not_read','weights':0})
assert all('error' not in x for x in rows)
print({'sources':len(rows),'lines':sum(x['lines'] for x in rows)})
