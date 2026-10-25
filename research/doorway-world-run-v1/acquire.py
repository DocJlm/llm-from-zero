from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
cache=R/'.references/doorway-world-run-v1';cache.mkdir(exist_ok=False)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
for name,url,scope in [
    ('pytorch29-ddp.html','https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html','partial: input sharding, gradient averaging and no_sync warning; web lines68-74,114-124,298-315'),
    ('pytorch29-amp.html','https://docs.pytorch.org/docs/2.9/notes/amp_examples.html','partial: modular autocast/scaler and effective-batch gradient accumulation; web lines68-75,134-172')]:
    with opener.open(url,timeout=40) as response:raw=response.read()
    p=cache/name;p.write_bytes(raw)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading':scope})
(D/'acquisition.json').write_text(json.dumps({'files':rows,'runtime':'existing torch2.9.1+cpu','no_full_reading_credit':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'cached_files':len(rows),'full_reading_credit':0}))
