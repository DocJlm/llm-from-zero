import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
import numpy as np

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def json_bytes(value):return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf8')
def read_json(path):return json.loads(Path(path).read_text('utf8'))
def write_json(path,value):atomic(path,json_bytes(value))
def atomic(path,raw):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=p.name+'.',suffix='.tmp',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(name,p)
    finally:
        if Path(name).exists():Path(name).unlink()
def confined(root,relative):
    root=Path(root).resolve();p=(root/relative).resolve()
    if Path(relative).is_absolute() or not p.is_relative_to(root):raise ValueError('Path escapes input package')
    return p
def lock(path,root):
    p=Path(path);return {'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)}
def arrays_bytes(arrays):
    result=io.BytesIO()
    with zipfile.ZipFile(result,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,a in sorted(arrays.items()):
            if not name.replace('_','').isalnum():raise ValueError('Array name')
            b=io.BytesIO();np.save(b,np.asarray(a),allow_pickle=False)
            info=zipfile.ZipInfo(name+'.npy',(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b.getvalue(),compresslevel=6)
    return result.getvalue()
def save_arrays(path,arrays):atomic(path,arrays_bytes(arrays))
def signature():
    folder=Path(__file__).parent
    return hashlib.sha256(json_bytes({p.name:digest(p) for p in sorted(folder.glob('*.py'))})).hexdigest()
