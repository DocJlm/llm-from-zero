"""Serialization and identity only; no task answer or corpus generation logic."""
from pathlib import Path
import hashlib,json,math
ROOT=Path(__file__).resolve().parent
SOURCE_FILES=['common.py','corpus.py','oracle.py','rules.py','mechanisms.py','run.py','verify_saved.py','test_contracts.py',
 'config.json','expected.json','README.md','DESIGN.md','SOURCES.md','LICENSE.md']
OUTPUT_FILES=['problems.jsonl','answers.jsonl','worlds.jsonl','predictions.jsonl','scores.json','mechanisms.json','generation.json']
BASELINES=['full','wrong-zone','first-half','always-open']
def require(ok,message):
 if not ok:raise ValueError(message)
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def identity(p):
 b=Path(p).read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def _pairs(items):
 out={}
 for k,v in items:require(k not in out,'duplicate JSON key: '+k);out[k]=v
 return out
def _constant(s):raise ValueError('non-finite JSON constant: '+s)
def _finite(x):
 if isinstance(x,float):require(math.isfinite(x),'non-finite JSON number')
 elif isinstance(x,dict):
  for y in x.values():_finite(y)
 elif isinstance(x,list):
  for y in x:_finite(y)
def loads(s):
 x=json.loads(s,object_pairs_hook=_pairs,parse_constant=_constant);_finite(x);return x
def read(p):return loads(Path(p).read_text('utf8'))
def rows(p):
 lines=Path(p).read_text('utf8').splitlines();require(bool(lines) and all(x.strip() for x in lines),'empty JSONL row/file')
 return [loads(x) for x in lines]
def save(p,x):
 with Path(p).open('x',encoding='utf8',newline='\n') as f:f.write(canonical(x)+'\n')
def save_rows(p,items):
 with Path(p).open('x',encoding='utf8',newline='\n') as f:
  for x in items:f.write(canonical(x)+'\n')
def same(a,b,label):require(canonical(a)==canonical(b),label+' mismatch')
def keys(x,names,label):require(type(x) is dict and set(x)==set(names),label+' keys')
def integer(x,lo,hi,label):require(type(x) is int and lo<=x<=hi,label+' integer/range')
