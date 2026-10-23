"""Strict portable identities and files. Adapted from this book's original Labs145/146."""
from pathlib import Path
import hashlib,json
SCHEMA='state-budget147-v2'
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
def reject(x):raise ValueError('Nonfinite JSON: '+x)
def read_json(p):return json.loads(Path(p).read_text(encoding='utf8'),object_pairs_hook=pairs,parse_constant=reject)
def read_jsonl(p):return [json.loads(s,object_pairs_hook=pairs,parse_constant=reject) for s in Path(p).read_text(encoding='utf8').splitlines()]
def write_json(p,x):Path(p).write_bytes(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False).encode('utf8')+b'\n')
def write_jsonl(p,rows):Path(p).write_bytes(b''.join(canonical(x)+b'\n' for x in rows))
def new_dir(p):
 p=Path(p);require(not p.exists(),'Output exists; choose a fresh directory');p.mkdir(parents=True);return p
def load_file(path,name):
 root=Path(path);m=read_json(root/'MANIFEST.json');require(m.get('schema')==SCHEMA and name in m['files'],'Dataset schema/file');require(file_sha(root/name)==m['files'][name],'Data SHA mismatch');return read_jsonl(root/name),digest(m)
