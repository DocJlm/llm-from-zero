"""Download already-public saved outputs, not weights or new model inference."""
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/cola-code-v1/reference-output'
C.mkdir(exist_ok=False);sha='7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c'
tree=json.loads((R/'.references/cola-primary-v1/repo/tree.json').read_bytes())
blobs={x['path']:x for x in tree['tree'] if x['type']=='blob'}
tasks=['lambada','mmlu','obqa','hellaswag','race','siqa','squad','story_cloze']
def fetch(task):
    rel=f'eval_output/tasks_default/{task}.jsonl';url=f'https://raw.githubusercontent.com/ByteDance-Seed/Cola-DLM/{sha}/{rel}'
    op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as resp:b=resp.read()
    git_sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert git_sha==blobs[rel]['sha'] and len(b)==blobs[rel]['size']
    p=C/f'{task}.jsonl'
    with p.open('xb') as f:f.write(b)
    return {'path':p.relative_to(R).as_posix(),'url':url,'kind':'published_generated_output',
        'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':git_sha,
        'reading_status':'not_manually_read_row_by_row'}
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,tasks))
(D/'reference-output-acquisition.json').write_text(json.dumps({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'repository_commit':sha,'files':rows,'new_model_calls':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'new_model_calls':0}))
