"""Deterministic IO for the original faithful-cells experiment."""
from pathlib import Path
import hashlib,json

def require(ok,message):
    if not ok:raise ValueError(message)
def canonical(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'))
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read_json(p):return json.loads(Path(p).read_bytes())
def read_rows(p):return [json.loads(s) for s in Path(p).read_text(encoding='utf8').splitlines() if s]
def write_json(p,x):
    with Path(p).open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def write_rows(p,rows):
    with Path(p).open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(canonical(row)+'\n')
def new_dir(p):p=Path(p);p.mkdir(parents=True,exist_ok=False);return p
def inventory(root):return [{'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(Path(root).rglob('*')) if p.is_file()]
