"""Fetch only fixed-commit source needed for the adopted World2 concepts; no imports."""
from pathlib import Path
import concurrent.futures, hashlib, json, urllib.request
R=Path(__file__).resolve().parents[2]; D=Path(__file__).parent
C=R/'.references/hunyuan-world-primary-v1'
pin=json.loads((D/'repository-pin.json').read_text(encoding='utf8'))['commit']
tree=json.loads((C/'tree.json').read_text(encoding='utf8'))
files={r['path']:r for r in tree['tree'] if r['type']=='blob'}
targets=['hyworld2/worldrecon/hyworldmirror/models/layers/norm_rope.py',
         'hyworld2/panogen/pipeline_with_qwen_image.py',
         'hyworld2/worldgen/src/depth_alignment.py',
         'hyworld2/worldgen/world_gs_trainer.py',
         'hyworld2/worldgen/src/retrieval_wm.py',
         'hyworld2/worldgen/gen_gs_data.py']
def fetch(rel):
    row=files[rel]; url=f'https://raw.githubusercontent.com/Tencent-Hunyuan/HY-World-2.0/{pin}/{rel}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(url,timeout=60) as response:raw=response.read(2*1024*1024+1)
    assert len(raw)<=2*1024*1024
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['sha']
    out=C/'HY-World-2.0'/rel;out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as f:f.write(raw)
    return {'path':out.relative_to(R).as_posix(),'url':url,'bytes':len(raw),
            'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':row['sha'],
            'lines':len(raw.decode('utf8').splitlines()),'reading':'downloaded_not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
with (D/'acquisition-code-v1.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'downloaded_sources':len(rows),'reading_credit':0,'weights':0}))
