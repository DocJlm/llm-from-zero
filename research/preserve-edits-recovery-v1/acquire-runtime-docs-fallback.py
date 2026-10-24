from pathlib import Path
import urllib.request,subprocess,json,hashlib,inspect,torch.serialization,os
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/preserve-edits-recovery-v1'
assert C.exists() and not list(C.iterdir())
os.environ['HTTPS_PROXY']='http://127.0.0.1:7897'
sha=subprocess.check_output(['gh','api','repos/pytorch/pytorch/commits/v2.9.1','--jq','.sha'],text=True,encoding='utf8').strip();assert len(sha)==40
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}));records=[]
for local,path,scope in [('ddp-2.9.1.py','torch/nn/parallel/distributed.py','Only selected DDP documentation parameters, initialization and gradient reduction semantics; source body not full-read.'),('serialization-2.9.1.rst','docs/source/notes/serialization.rst','Only ZIP file format, state_dict and weights_only sections; not full file.')]:
    url=f'https://raw.githubusercontent.com/pytorch/pytorch/{sha}/{path}'
    with opener.open(url,timeout=45) as response:body=response.read();status=response.status
    p=C/local;p.write_bytes(body);records.append({'path':p.relative_to(R).as_posix(),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'url':url,'revision':sha,'HTTP_status':status,'reading_status':'downloaded_for_bounded_section_verification','scope':scope})
source,start=inspect.getsourcelines(torch.serialization._open_zipfile_writer_file.__init__);body=''.join(source).encode();p=C/'torch-serialization-writer-2.9.1.txt';p.write_bytes(body)
records.append({'path':p.relative_to(R).as_posix(),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'installed_source':inspect.getsourcefile(torch.serialization._open_zipfile_writer_file),'torch':torch.__version__,'lines':[start,start+len(source)-1],'reading_status':'partial_installed_source_read','scope':'Only the 21-line constructor; non-ASCII FileIO fallback. No full-file credit.'})
with (D/'runtime-doc-sources.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'revision':sha,'initial_HTML_snapshot_failure':'HTTP403; web text sections were accessible and read. Official pinned GitHub sources used for local snapshots.','files':records},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'revision':sha,'cache_files':len(records)},ensure_ascii=False))
