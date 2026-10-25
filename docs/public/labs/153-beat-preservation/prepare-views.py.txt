"""Rebuild all minimal views from frozen master data; no train or model call."""
from pathlib import Path
import argparse,json
from protocol import Store,write_json,new_dir,sha
from views import make_view

MASTER='2fd6c7be6e9c3f51cef4b3b95cd38eefb2ecf0c86d2542ed169c74825cf4f106'
def prepare(data,output,contract):
    source=Store(data)
    if source.manifest['identity']!=MASTER:raise ValueError('unexpected master dataset identity')
    if Path(contract).exists():raise ValueError('contract output already exists')
    out=new_dir(output);views={}
    for split in ('train','dev','test','smoke'):
        for family in ('G','E'):
            key=split+family;actual_split='test' if split=='smoke' else split
            r=make_view(data,out/key,family,actual_split,smoke=split=='smoke',targets=split in ('train','dev'))
            store=Store(out/key);requests=store.rows('requests.jsonl','requests')
            views[key]={**r,'split':actual_split,'relative_root':key,'request_ids':sorted(x['request_id'] for x in requests),'manifest_sha256':sha((out/key/'manifest.json').read_bytes())}
            print(json.dumps({'key':key,**r}),flush=True)
    result={'version':'bp-runtime-contract-v1','master_identity':MASTER,'views':views,'note':'Public IDs and identities only; no event times, waveform values or target amplitudes.'}
    write_json(Path(contract),result);return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);p.add_argument('--contract',required=True);a=p.parse_args();prepare(a.data,a.output,a.contract)
