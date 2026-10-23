"""Stable JSON, strict input parsing and non-overwriting outputs."""
from pathlib import Path
import hashlib,json,re
VERSION='proof-population-core-v1'
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def file_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def unique_pairs(pairs):
 out={}
 for k,v in pairs:
  if k in out:raise ValueError('duplicate JSON key: '+k)
  out[k]=v
 return out
def loads(text):return json.loads(text,object_pairs_hook=unique_pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON '+x)))
def read(path):return loads(Path(path).read_text(encoding='utf8'))
def read_lines(path):return [loads(s) for s in Path(path).read_text(encoding='utf8').splitlines() if s.strip()]
def write(path,x):
 p=Path(path)
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def write_lines(path,rows):
 with Path(path).open('x',encoding='utf8',newline='\n') as f:
  for row in rows:f.write(canonical(row)+'\n')
def new_output(path):
 p=Path(path);p.mkdir(parents=True,exist_ok=False);return p
def lexical_units(x):return len(re.findall(r'\w+|[^\w\s]',canonical(x)))
def source_identity():return digest({p.name:file_sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
def tuple_tree(x):return tuple(tuple_tree(y) for y in x) if isinstance(x,list) else x
