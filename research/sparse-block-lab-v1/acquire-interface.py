from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-msa-interface-v1'
rev='80434d7f67877c6570ca19cac444b84bc9855dac'
def get(name):
    p=C/name;assert not p.exists();url=f'https://raw.githubusercontent.com/MiniMax-AI/MSA/{rev}/python/fmha_sm100/cute/{name}'
    with urllib.request.urlopen(url,timeout=45) as r:
        b=r.read(1024*1024+1);status=r.status
    assert len(b)<=1024*1024;p.write_bytes(b)
    return {'path':p.relative_to(R).as_posix(),'url':url,'revision':rev,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'acquisition_state':'not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:rows=list(ex.map(get,['interface.py','sparse_index_utils.py']))
(D/'interface-acquisition.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8');print(json.dumps(rows))
