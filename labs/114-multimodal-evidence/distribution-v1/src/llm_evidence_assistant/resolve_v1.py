"""Read-only CLI for one locator, with separate trusted state and candidate files."""
from pathlib import Path
import argparse,json,math,sys
from .evidence_v1 import Bundle,EvidenceError,exact_keys,need

def load_json(path):
    with Path(path).open('rb') as f:data=f.read(65537)
    need(len(data)<=65536,'json_too_large')
    def pairs(items):
        out={}
        for key,value in items:
            need(key not in out,'duplicate_key');out[key]=value
        return out
    def invalid(_):raise EvidenceError('nonfinite_json')
    try:value=json.loads(data.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)
    except (UnicodeError,json.JSONDecodeError,RecursionError,ValueError) as exc:
        if isinstance(exc,EvidenceError):raise
        raise EvidenceError('invalid_json') from exc
    def check(v,depth=0):
        need(depth<=16,'json_too_deep')
        if type(v) is float:need(math.isfinite(v),'nonfinite_json')
        if type(v) is str:need(not any(0xD800<=ord(c)<=0xDFFF for c in v),'invalid_unicode')
        if type(v) is list:
            for item in v:check(item,depth+1)
        if type(v) is dict:
            for k,item in v.items():check(k,depth+1);check(item,depth+1)
    check(value);return value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',required=True);parser.add_argument('--catalog-sha256',required=True)
    parser.add_argument('--state',required=True,help='Trusted operator snapshot, never supplied by a model')
    parser.add_argument('--candidate',required=True);parser.add_argument('--read-historical',action='store_true')
    args=parser.parse_args()
    try:
        state=load_json(args.state);exact_keys(state,{'allowed_assets','current_heads'})
        need(type(state['allowed_assets']) is list and all(type(x) is str for x in state['allowed_assets']),'invalid_state')
        need(type(state['current_heads']) is dict and all(type(k) is str and type(v) is str for k,v in state['current_heads'].items()),'invalid_state')
        result=Bundle(args.bundle,args.catalog_sha256,state['allowed_assets'],state['current_heads']).resolve(load_json(args.candidate),read_historical=args.read_historical)
        print(json.dumps(result,ensure_ascii=False));return 0
    except EvidenceError as exc:print(json.dumps({'status':'rejected','code':exc.code}));return 2
    except OSError as exc:print(json.dumps({'status':'rejected','code':'file_io','error_type':type(exc).__name__}));return 2

if __name__=='__main__':raise SystemExit(main())
