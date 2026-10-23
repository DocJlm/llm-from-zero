"""Original lab I/O. Refuse overwrites; canonical JSON is portable across cwd/OS."""
from pathlib import Path
import hashlib,json

def encoded(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf8')
def digest(x):return hashlib.sha256(encoded(x)).hexdigest()
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):
    with Path(p).open('xb') as f:f.write(encoded(x))
def lines(p,rows):
    with Path(p).open('xb') as f:
        for row in rows:f.write(encoded(row))
def load(p):return json.loads(Path(p).read_bytes())
def read_lines(p):return [json.loads(s) for s in Path(p).read_text(encoding='utf8').splitlines()]
def fresh(p):
    p=Path(p)
    if p.exists():raise ValueError('Output already exists; choose a new output directory.')
    p.mkdir(parents=True);return p
def integer(x,low,high=None):return type(x) is int and x>=low and (high is None or x<=high)

BOS,EOS,QUERY,ANSWER,EVIDENCE,FILL=1,2,3,4,5,7
VOCAB=['PAD','BOS','EOS','QUERY','ANSWER','EVIDENCE','RESERVED_6','FILL']+['KEY_'+str(i) for i in range(16)]+['RESERVED_'+str(i) for i in range(24,32)]+['NUMBER_'+str(i) for i in range(96)]
assert len(VOCAB)==128
