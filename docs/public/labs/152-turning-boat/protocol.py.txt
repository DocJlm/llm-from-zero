"""Original Lab152 public input protocol. No renderer, target or model imports."""
from pathlib import Path, PurePosixPath
import hashlib,json,re
ROOT=Path(__file__).resolve().parent
SPEC=json.loads((ROOT/'data-spec-v1.json').read_bytes())
VOCAB={'PAD':0,'BOS':1,'EOS':2,'BOAT':3,'FIRST':4,'LEFT':5,'RIGHT':6,'MARK':7,'TURN':8,'UP':9,'DOWN':10,'KEEP':11}
PUBLIC_KEYS={'id','text','source','source_sha256','mirror','mirror_sha256'}
def prompt(horizontal,vertical):
    assert horizontal in [-1,1] and vertical in [-1,1]
    h='左' if horizontal<0 else '右';v='上' if vertical<0 else '下'
    return f'让纸船先向{h}移动，到顶部短线正下方后转向{v}方；保持纸船外观和背景。'
PROMPTS={prompt(h,v):(h,v) for h in [-1,1] for v in [-1,1]}
def encode(text):
    if type(text) is not str or text not in PROMPTS:raise ValueError('prompt must exactly match the four frozen instructions')
    h,v=PROMPTS[text]
    return [1,3,4,5 if h<0 else 6,7,8,9 if v<0 else 10,11,2]
def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf8')
def digest(data):return hashlib.sha256(data).hexdigest()
def file_sha(path):return digest(Path(path).read_bytes())
def read_json(path):return json.loads(Path(path).read_bytes())
def jsonl(path):return [json.loads(line) for line in Path(path).read_bytes().splitlines() if line]
def write_json(path,obj):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False);f.write('\n')
def write_jsonl(path,items):
    with Path(path).open('xb') as f:
        for item in items:f.write(canonical(item)+b'\n')
def safe_path(root,relative):
    if type(relative) is not str or '\\' in relative:raise ValueError('relative paths must use forward slashes')
    p=PurePosixPath(relative)
    if p.is_absolute() or '..' in p.parts or ':' in relative or not p.parts:raise ValueError('unsafe relative path')
    root=Path(root).resolve();dest=(root/relative).resolve()
    if not dest.is_relative_to(root):raise ValueError('path escapes root')
    return dest
def validate_public(row):
    if type(row) is not dict or set(row)!=PUBLIC_KEYS:raise ValueError('public input keys differ from frozen schema')
    if not re.fullmatch(r'b152-[0-9a-f]{20}',row['id']):raise ValueError('bad request ID')
    encode(row['text'])
    for key in ['source','mirror']:
        sha=row[key+'_sha256']
        if not re.fullmatch(r'[0-9a-f]{64}',sha):raise ValueError('bad image digest')
        if row[key]!=f'frames/{sha}.png':raise ValueError('image path must match content digest')
    return row
def family_split(color,background,marker_color):
    choices=sorted([(b,m) for b in range(4) for m in range(2)],key=lambda bm:digest(f"{SPEC['split_seed']}:{color}:{bm[0]}:{bm[1]}".encode()))
    idx=choices.index((background,marker_color))
    return 'train' if idx<6 else 'val' if idx==6 else 'test'
def selected_requests(data,split,limit=0):
    if split not in ['train','val','test'] or type(limit) is not int or limit<0:raise ValueError('bad split or limit')
    rr=jsonl(Path(data)/'public'/f'{split}.jsonl')
    for r in rr:validate_public(r)
    if len({r['id'] for r in rr})!=len(rr):raise ValueError('duplicate request IDs')
    return rr if limit==0 else rr[:limit]
