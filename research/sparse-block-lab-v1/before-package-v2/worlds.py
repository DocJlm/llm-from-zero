"""Original chronological key/value revisions; no public benchmark text or API calls."""
import hashlib,random,re
from common import BOS,EOS,QUERY,ANSWER,EVIDENCE,FILL,integer,digest
SEED=20261023
SCHEMA='sparse-world-v1'

def split_map():
    ids=[f'w{i:04d}' for i in range(512)]
    ordered=sorted(ids,key=lambda s:hashlib.sha256(('split-v1:'+s).encode()).digest())
    return {w:('train' if i<320 else 'dev' if i<416 else 'test') for i,w in enumerate(ordered)}

def make_world(i):
    wid=f'w{i:04d}';rng=random.Random(int.from_bytes(hashlib.sha256(f'{SEED}:{wid}'.encode()).digest(),'big'))
    n=rng.randint(24,96);target=rng.randrange(16);kind=i%4
    last=[2,n//2,n-3,4*(n//8)][kind]
    positions=sorted(set([0,last//2,last]))
    records=[];prior={};versions={}
    for j in range(n):
        key=target if j in positions else rng.choice([x for x in range(16) if x!=target])
        value=rng.randrange(64)
        if key in prior and value==records[prior[key]]['value']:value=(value+1)%64
        rec={'id':f'{wid}-r{j:02d}','index':j,'key':key,'value':value,'revision':versions.get(key,0)+1,'parent':None if key not in prior else records[prior[key]]['id']}
        records.append(rec);prior[key]=j;versions[key]=rec['revision']
    return {'schema':SCHEMA,'world_id':wid,'seed':SEED,'kind':['early','middle','late','boundary'][kind],'records':records,'target_key':target}

def validate_world(w):
    if set(w)!={'schema','world_id','seed','kind','records','target_key'} or w['schema']!=SCHEMA:raise ValueError('world schema')
    if not isinstance(w['world_id'],str) or w['world_id'] not in split_map():raise ValueError('world id')
    if w['seed']!=SEED or not integer(w['target_key'],0,15) or w['kind'] not in ['early','middle','late','boundary']:raise ValueError('world metadata')
    rs=w['records']
    if not isinstance(rs,list) or not 24<=len(rs)<=96:raise ValueError('record count')
    prior={};versions={}
    for i,r in enumerate(rs):
        if set(r)!={'id','index','key','value','revision','parent'}:raise ValueError('record fields')
        if r['id']!=f"{w['world_id']}-r{i:02d}" or not integer(r['index'],0) or r['index']!=i:raise ValueError('record identity')
        if not integer(r['key'],0,15) or not integer(r['value'],0,63):raise ValueError('record value')
        key=r['key']
        if not integer(r['revision'],1) or r['revision']!=versions.get(key,0)+1 or r['parent']!=prior.get(key):raise ValueError('revision chain')
        prior[key]=r['id'];versions[key]=r['revision']
    if w['target_key'] not in prior:raise ValueError('no answer evidence')

def answer(w):
    r=next(r for r in reversed(w['records']) if r['key']==w['target_key'])
    return {'world_id':w['world_id'],'value':r['value'],'evidence_id':r['id'],'evidence_index':r['index']}

def request(w,view):
    if view not in ['compact','offset']:raise ValueError('view')
    offset=0 if view=='compact' else 3
    tokens=[BOS]+[FILL]*offset;positions=[]
    for r in w['records']:
        positions.append([len(tokens),len(tokens)+1]);tokens.extend([8+r['key'],32+r['value']])
    tokens.extend([QUERY,8+w['target_key'],ANSWER]);a=answer(w)
    target=[32+a['value'],EVIDENCE,32+a['evidence_index'],EOS]
    return {'schema':'sparse-request-v1','world_id':w['world_id'],'world_sha256':digest(w),'split':split_map()[w['world_id']],
            'view':view,'prompt_ids':tokens,'target_ids':target,'record_token_positions':positions,'target_key':w['target_key']}

def validate_request(r):
    expected={'schema','world_id','world_sha256','split','view','prompt_ids','target_ids','record_token_positions','target_key'}
    if set(r)!=expected or r['schema']!='sparse-request-v1':raise ValueError('request schema')
    if r['world_id'] not in split_map() or r['split']!=split_map()[r['world_id']]:raise ValueError('split identity')
    if not isinstance(r['world_sha256'],str) or re.fullmatch(r'[0-9a-f]{64}',r['world_sha256']) is None:raise ValueError('world digest format')
    if r['view'] not in ['compact','offset'] or not integer(r['target_key'],0,15):raise ValueError('view/key')
    p=r['prompt_ids'];t=r['target_ids'];positions=r['record_token_positions']
    if not isinstance(p,list) or not isinstance(t,list) or not all(integer(x,0,127) for x in p+t):raise ValueError('token ids')
    if len(t)!=4 or not integer(t[0],32,95) or t[1]!=EVIDENCE or not integer(t[2],32,127) or t[3]!=EOS:raise ValueError('response grammar')
    start=1+(0 if r['view']=='compact' else 3)
    if p[:start]!=[BOS]+[FILL]*(start-1) or p[-3:]!=[QUERY,8+r['target_key'],ANSWER]:raise ValueError('prompt grammar')
    n=len(positions)
    if not 24<=n<=96 or len(p)!=start+2*n+3 or len(p)+len(t)>203:raise ValueError('length')
    if positions!=[[start+2*j,start+2*j+1] for j in range(n)]:raise ValueError('token positions')
    if not all(integer(p[a],8,23) and integer(p[b],32,95) for a,b in positions):raise ValueError('record grammar')
    latest=[i for i,(a,b) in enumerate(positions) if p[a]==8+r['target_key']]
    if not latest or t[2]!=32+latest[-1] or t[0]!=p[positions[latest[-1]][1]]:raise ValueError('answer not latest visible evidence')

