"""Original Lab143 I/O and strict numeric contracts; no network or model loading."""
from pathlib import Path
import hashlib,json,math

def encoded(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf8')
def digest(x):return hashlib.sha256(encoded(x)).hexdigest()
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):
    with Path(p).open('xb') as f:f.write(encoded(x))
def lines(p,rows):
    with Path(p).open('xb') as f:
        for row in rows:f.write(encoded(row))
def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON key: '+k)
        out[k]=v
    return out
def _constant(x):raise ValueError('Non-finite JSON constant: '+x)
def parse(raw):return json.loads(raw,object_pairs_hook=_pairs,parse_constant=_constant)
def load(p):return parse(Path(p).read_bytes())
def read_lines(p):return [parse(s) for s in Path(p).read_text(encoding='utf8').splitlines()]
def fresh(p):
    p=Path(p)
    if p.exists():raise ValueError('Output already exists; choose a new output directory.')
    p.mkdir(parents=True);return p
def integer(x,low=0,high=None):return type(x) is int and x>=low and (high is None or x<=high)
def number(x):return type(x) in (int,float) and math.isfinite(x)
def sha_string(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def require(condition,message):
    if not condition:raise ValueError(message)
