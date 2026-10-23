from pathlib import Path
import hashlib,json,urllib.request,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;cache=R/'.references/proof-population-neural-v1';cache.mkdir(parents=True,exist_ok=False)
urls={'sdpa':'https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html','ddp':'https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html','load':'https://docs.pytorch.org/docs/2.9/generated/torch.load.html'}
client=urllib.request.build_opener(urllib.request.ProxyHandler({'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}));rows=[]
for name,url in urls.items():
 with client.open(url,timeout=45) as response:data=response.read();status=response.status
 p=cache/(name+'.html');p.write_bytes(data);rows.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'http_status':status,'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reading_scope':'Only adopted API sections, not full page reading'})
(D/'cache-file-index.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8');print({'snapshots':len(rows)})
