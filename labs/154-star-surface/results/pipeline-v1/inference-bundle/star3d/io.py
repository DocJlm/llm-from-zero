import hashlib
import json
import os
from pathlib import Path
import tempfile

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load_json(path):return json.loads(Path(path).read_text('utf8'))

def write_json(path,obj):
    atomic_bytes(path,(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))

def atomic_bytes(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if Path(tmp).exists():Path(tmp).unlink()

def confined(root,relative):
    root=Path(root).resolve();p=(root/relative).resolve()
    if not p.is_relative_to(root) or Path(relative).is_absolute():raise ValueError('Path escapes package')
    return p

def source_signature():
    folder=Path(__file__).parent
    rows={p.name:digest(p) for p in sorted(folder.glob('*.py'))}
    return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
