"""Strict portable files and identities. No torch dependency."""
from pathlib import Path
import hashlib,json,math
SCHEMA='expert-cache-145-v1'
def require(ok,message):
 if not ok:raise ValueError(message)
def integer(x,lo=0,hi=10**9):return type(x) is int and lo<=x<=hi
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pairs(xs):
 d={}
 for k,v in xs:require(k not in d,'Duplicate JSON key');d[k]=v
 return d
def reject_constant(x):raise ValueError('Nonfinite JSON constant: '+x)
def read_json(p):return json.loads(Path(p).read_text(encoding='utf8'),object_pairs_hook=pairs,parse_constant=reject_constant)
def read_jsonl(p):return [json.loads(s,object_pairs_hook=pairs,parse_constant=reject_constant) for s in Path(p).read_text(encoding='utf8').splitlines()]
def write_json(p,x):Path(p).write_bytes(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False).encode()+b'\n')
def write_jsonl(p,xs):Path(p).write_bytes(b''.join(canonical(x)+b'\n' for x in xs))
def new_dir(p):
 p=Path(p);require(not p.exists(),'Output exists; choose a fresh directory');p.mkdir(parents=True);return p
def manifest(p):
 m=read_json(Path(p)/'MANIFEST.json');require(m.get('schema')==SCHEMA,'Dataset schema mismatch');return m
def load_file(p,name):
 p=Path(p);m=manifest(p);require(name in m['files'],'Unlisted data file');require(file_sha(p/name)==m['files'][name],'Data SHA mismatch');return read_jsonl(p/name),digest(m)
