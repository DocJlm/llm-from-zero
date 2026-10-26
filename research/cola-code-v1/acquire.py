"""Fetch selected fixed-commit source text; check against known Git blob IDs."""
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/cola-code-v1/repo'
sha='7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c'
tree=json.loads((R/'.references/cola-primary-v1/repo/tree.json').read_bytes())
blobs={x['path']:x for x in tree['tree'] if x['type']=='blob'}
paths=['docs/'+base+suffix+'.md' for base in ['architecture','model_card','inference'] for suffix in ['', '_zh']]
paths += ['cola_dlm/'+name+'.py' for name in ['__init__','configuration_cola_dit','configuration_cola_vae',
    'attention_utils','modeling_cola_vae','modeling_cola_dit','inference','engine','dataloader','optim']]
paths += ['scripts/acc_calc.py','scripts/run_benchmark.sh','scripts/cola_pretrain.py','scripts/cola_vae_finetune.py']
paths += ['tests/'+name+'.py' for name in ['test_attention_utils','test_attn_equivalence','test_package','test_prompt_template']]
paths += ['eval_output/accuracy_summary.csv']
assert len(paths)==25 and all(x in blobs for x in paths)
def fetch(rel):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    url=f'https://raw.githubusercontent.com/ByteDance-Seed/Cola-DLM/{sha}/{rel}'
    op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as resp:b=resp.read()
    blob_sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert blob_sha==blobs[rel]['sha'] and len(b)==blobs[rel]['size'],rel
    with p.open('xb') as f:f.write(b)
    return {'path':p.relative_to(R).as_posix(),'repository_path':rel,'url':url,'kind':'source',
        'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob_sha,
        'status_at_acquisition':'not_read'}
with ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(fetch,paths))
(D/'acquisition.json').write_text(json.dumps({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'repository_commit':sha,'files':rows,'weights_downloaded':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'git_blobs_verified':len(rows)},ensure_ascii=False))
