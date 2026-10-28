"""Stable file/JSON helpers and this experiment's original 128-symbol alphabet."""
from pathlib import Path
import hashlib,json
if not __debug__:
    raise RuntimeError('optimized_python_not_supported: run without -O')
ROOT=Path(__file__).resolve().parent
CONTROL=['PAD','BOS','EOS','SET','CANCEL','ASK','ANS','REF','END','UNKNOWN','NONE','NOTE']
VOCAB=CONTROL+[f'RESERVED{i}' for i in range(12,16)]+[f'E{i}' for i in range(8)]+[f'R{i}' for i in range(64)]+[f'V{i}' for i in range(8)]+[f'RESERVED{i}' for i in range(96,128)]
TOKEN_ID={text:i for i,text in enumerate(VOCAB)}
RULES=('replay','last_arrival','ignore_cancel','right_value_last_reference')
VIEWS=('V0','V1','V2','V3');SPLITS=('train','dev','test')
SLICES=('all_cancelled','only_highest_cancelled','same_value_different_revision','late_lower_revision')
ARTIFACTS=('worlds.jsonl','cases.jsonl','predictions.jsonl','metrics.json','split-manifest.json')
def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest_json(obj):return hashlib.sha256(canonical(obj).encode('utf8')).hexdigest()
def file_record(path,name=None):
    path=Path(path);h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return {'path':name or path.name,'bytes':path.stat().st_size,'sha256':h.hexdigest()}
def unique_object(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('duplicate_json_key:'+key)
        out[key]=value
    return out
def decode(text):
    return json.loads(text,object_pairs_hook=unique_object,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite_json:'+x)))
def read_json(path):return decode(Path(path).read_text('utf8'))
def read_lines(path):
    with Path(path).open(encoding='utf8') as f:
        for line in f:
            if not line.strip():raise ValueError('blank_jsonl_record')
            yield decode(line)
def write_json(path,obj):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:f.write(canonical(obj)+'\n')
def source_records():
    # expected.json is a separately frozen output anchor, not a generator input.
    names=['common.py','config.json','corpus.py','rules.py','oracle.py','metrics.py','run.py','verify_saved.py','test_contracts.py','README.md','DESIGN.md','SOURCES.md','LICENSE.md']
    return [file_record(ROOT/name) for name in names]
def display(ids):return ' '.join(VOCAB[x] for x in ids)
