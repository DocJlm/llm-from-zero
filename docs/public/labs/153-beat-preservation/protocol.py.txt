"""Small, strict file protocol shared by Lab153 command-line entry points."""
from pathlib import Path
import hashlib,json,math,io,wave
import numpy as np

VERSION='bp-data-v1'
SR=8000; SAMPLES=32000; RATE=50; STEPS=200; CHANNELS=4; BLOCK=160
FREQS=(400,700,1100,100)
SCALES=np.array([.25,.25,.25,.1],dtype=np.float32)
VOCAB=['PAD','G','E']+[f'T{c}_A{a}' for c in range(3) for a in [12,16,20]]+['BG04','BG08','N1','N2','N3','HALF','MUTE','BG_MUTE']
TOKEN_ID={s:i for i,s in enumerate(VOCAB)}
class ProtocolError(ValueError):pass
def integer(x,lo,hi,name):
    if type(x) is not int or not lo<=x<=hi:raise ProtocolError(f'{name}: expected integer {lo}..{hi}')
    return x
def canonical(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf8')
def sha(data):return hashlib.sha256(data).hexdigest()
def unique_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ProtocolError(f'duplicate JSON key: {k}')
        d[k]=v
    return d
def parse_json(b):
    def invalid(x):raise ProtocolError(f'nonfinite JSON constant: {x}')
    return json.loads(b.decode('utf8'),object_pairs_hook=unique_pairs,parse_constant=invalid)
def path_in(root,name):
    if not isinstance(name,str) or not name or '\\' in name:raise ProtocolError('invalid relative path')
    rel=Path(name)
    if rel.is_absolute() or '..' in rel.parts or ':' in name:raise ProtocolError('path escape')
    root=Path(root).resolve();p=(root/rel).resolve()
    if not p.is_relative_to(root):raise ProtocolError('resolved path escape')
    return p
def new_dir(path):
    p=Path(path);p.mkdir(parents=True,exist_ok=False);return p
def write_bytes(path,data):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data)
def write_json(path,x):write_bytes(path,canonical(x))
def jsonl_bytes(rows):return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n' for x in rows).encode('utf8')
def jsonl_read(b):return [parse_json(x.encode()) for x in b.decode('utf8').splitlines() if x.strip()]
def controls_bytes(a):
    a=np.asarray(a,dtype='<f4')
    if a.shape!=(STEPS,CHANNELS) or not np.isfinite(a).all():raise ProtocolError('control shape/finite')
    out=io.BytesIO();np.save(out,a,allow_pickle=False);return out.getvalue()
def controls_read(b):
    a=np.load(io.BytesIO(b),allow_pickle=False)
    if a.dtype!=np.dtype('<f4') or a.shape!=(STEPS,CHANNELS) or not np.isfinite(a).all():raise ProtocolError('control dtype/shape/finite')
    return a
def wav_read(b,strict=True):
    try:
        with wave.open(io.BytesIO(b),'rb') as f:
            info=(f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes(),f.getcomptype());raw=f.readframes(f.getnframes())
    except (wave.Error,EOFError) as e:raise ProtocolError('invalid WAV') from e
    if strict and info!=(1,2,SR,SAMPLES,'NONE'):raise ProtocolError(f'WAV protocol {info}')
    if info[1]!=2 or len(raw)!=info[0]*info[1]*info[3]:raise ProtocolError('WAV payload length')
    return np.frombuffer(raw,dtype='<i2').astype(np.float64).reshape(-1,info[0])/32767,info
def validate_tokens(tokens):
    if not isinstance(tokens,list) or len(tokens)!=7 or any(type(t) is not str or t not in TOKEN_ID for t in tokens):raise ProtocolError('seven vocabulary tokens required')
    if tokens[0]=='G':
        if any(not t.startswith('T') for t in tokens[1:4]) or tokens[4] not in ('BG04','BG08') or tokens[5:]!=['PAD','PAD']:raise ProtocolError('G slot roles')
        if sorted(int(t[1]) for t in tokens[1:4])!=[0,1,2]:raise ProtocolError('G tone permutation')
    elif tokens[0]=='E':
        if tokens[1:5]!=['PAD']*4:raise ProtocolError('E cannot contain target class/strength/background tokens')
        if tokens[6]=='BG_MUTE':
            if tokens[5]!='PAD':raise ProtocolError('background edit has no ordinal')
        elif tokens[6] in ('HALF','MUTE'):
            if tokens[5] not in ('N1','N2','N3'):raise ProtocolError('E ordinal')
        else:raise ProtocolError('E action')
    else:raise ProtocolError('task family token')
    return [TOKEN_ID[t] for t in tokens]

class Store:
    def __init__(self,root,allowed_roles=None):
        self.root=Path(root).resolve();self.audit=[]
        raw=(self.root/'manifest.json').read_bytes();self.manifest=parse_json(raw)
        if self.manifest.get('version')!=VERSION:raise ProtocolError('manifest version')
        payload={k:v for k,v in self.manifest.items() if k!='identity'}
        if sha(canonical(payload))!=self.manifest.get('identity'):raise ProtocolError('manifest identity')
        self.files=self.manifest['files'];self.allowed_roles=set(allowed_roles) if allowed_roles else None
        self.audit.append({'path':'manifest.json','sha256':sha(raw),'role':'manifest','bytes':len(raw)})
    def read(self,name,role):
        if self.allowed_roles is not None and role not in self.allowed_roles:raise ProtocolError('read role forbidden')
        if name not in self.files:raise ProtocolError('file absent from manifest')
        spec=self.files[name]
        if spec['role']!=role:raise ProtocolError('role mismatch')
        data=path_in(self.root,name).read_bytes()
        if len(data)!=spec['bytes'] or sha(data)!=spec['sha256']:raise ProtocolError('file identity changed')
        self.audit.append({'path':name,'sha256':spec['sha256'],'role':role,'bytes':len(data)})
        return data
    def json(self,name,role):return parse_json(self.read(name,role))
    def rows(self,name,role):return jsonl_read(self.read(name,role))
    def controls(self,name,role):return controls_read(self.read(name,role))

class Builder:
    def __init__(self,root):self.root=new_dir(root);self.files={}
    def put(self,name,data,role):
        if name in self.files:
            if self.files[name]['sha256']!=sha(data) or self.files[name]['role']!=role:raise ProtocolError('conflicting reused path')
            return name
        write_bytes(path_in(self.root,name),data);self.files[name]={'sha256':sha(data),'bytes':len(data),'role':role};return name
    def json(self,name,obj,role):return self.put(name,canonical(obj),role)
    def finish(self,kind,extra=None):
        out={'version':VERSION,'kind':kind,'files':self.files,**(extra or {})};out['identity']=sha(canonical(out));write_json(self.root/'manifest.json',out);return out
