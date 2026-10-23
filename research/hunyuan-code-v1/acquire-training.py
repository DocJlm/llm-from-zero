import json,concurrent.futures
from acquire import fetch,R,D,old
head=json.loads((old/'github-head.json').read_bytes())['sha']
targets=[(f'github/{name}',f'https://raw.githubusercontent.com/Tencent-Hunyuan/Tencent-Hunyuan-Large/{head}/{name}') for name in ['train/requirements.txt','train/ds_zero3_offload_no_auto.json']]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(fetch,targets))
p=R/'research/manifests/hunyuan-code-v1.json';m=json.loads(p.read_bytes());m['sources'].extend(rows);p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(rows,ensure_ascii=False))
