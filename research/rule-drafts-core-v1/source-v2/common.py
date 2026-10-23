"""Original Lab148 strict JSON and portable identities; standard library only."""
from pathlib import Path
import hashlib,json
SCHEMA='rule-drafts148-v1'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pairs(items):
 out={}
 for k,v in items:require(k not in out,'Duplicate JSON key');out[k]=v
 return out
def reject(x):raise ValueError('Nonfinite JSON '+x)
def loads(s):return json.loads(s,object_pairs_hook=pairs,parse_constant=reject)
def read_json(p):return loads(Path(p).read_text(encoding='utf8'))
def read_jsonl(p):return [loads(s) for s in Path(p).read_text(encoding='utf8').splitlines()]
def write_json(p,x):
 with Path(p).open('xb') as f:f.write(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False).encode()+b'\n')
def write_jsonl(p,rows):
 with Path(p).open('xb') as f:
  for row in rows:f.write(canonical(row)+b'\n')
def new_dir(p):
 p=Path(p);require(not p.exists(),'Output exists; choose a fresh directory');p.mkdir(parents=True);return p
def load_rows(root,name):
 root=Path(root);m=read_json(root/'MANIFEST.json');require(m['schema']==SCHEMA and name in m['files'],'Dataset identity/file');require(file_sha(root/name)==m['files'][name],'Data SHA');return read_jsonl(root/name),digest(m)
