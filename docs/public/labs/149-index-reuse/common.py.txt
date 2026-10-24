"""Small deterministic IO helpers for original Lab149."""
from pathlib import Path
import hashlib,json,math
def require(ok,message):
 if not ok:raise ValueError(message)
def integer(x,lo=0,hi=10**9):return type(x) is int and lo<=x<=hi
def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(obj):return hashlib.sha256(canonical(obj).encode()).hexdigest()
def file_record(p,root):return {'path':Path(p).relative_to(root).as_posix(),'bytes':Path(p).stat().st_size,'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest()}
def read_json(p):return json.loads(Path(p).read_bytes())
def write_json(p,obj):
 with Path(p).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def read_jsonl(p):
 with Path(p).open(encoding='utf8') as f:return [json.loads(x) for x in f if x.strip()]
def output_dir(p):p=Path(p);p.mkdir(parents=True,exist_ok=False);return p
