from pathlib import Path
import urllib.request,json,hashlib,inspect,torch.serialization
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/preserve-edits-recovery-v1';C.mkdir(exist_ok=False)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}));records=[]
specs=[('ddp-2.9.html','https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html','Partial web text: initialization/data sharding and find_unused_parameters parameter; not full page.'),('serialization-2.9.html','https://docs.pytorch.org/docs/2.9/notes/serialization.html','Partial web text: ZIP serialization format and weights_only section; not full page.')]
for name,url,scope in specs:
    with opener.open(url,timeout=45) as response:body=response.read();status=response.status;final=response.geturl()
    p=C/name;p.write_bytes(body);records.append({'path':p.relative_to(R).as_posix(),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'url':url,'final_url':final,'HTTP_status':status,'reading_status':'partial_web_text_read','scope':scope})
source,start=inspect.getsourcelines(torch.serialization._open_zipfile_writer_file.__init__);body=''.join(source).encode();p=C/'torch-serialization-writer-2.9.1.txt';p.write_bytes(body)
records.append({'path':p.relative_to(R).as_posix(),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'installed_source':inspect.getsourcefile(torch.serialization._open_zipfile_writer_file),'torch':torch.__version__,'lines':[start,start+len(source)-1],'reading_status':'partial_installed_source_read','scope':'Only _open_zipfile_writer_file.__init__; non-ASCII FileIO fallback. Not full serialization.py reading.'})
with (D/'runtime-doc-sources.json').open('x',encoding='utf8',newline='\n') as f:json.dump(records,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'cache_files':len(records),'reading':'three bounded partial sources, zero full-file or Datawhale credit'},ensure_ascii=False))
