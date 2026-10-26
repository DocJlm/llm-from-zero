"""File/identity/shape utilities. No policy or truth inference is implemented here."""
from pathlib import Path
import gzip,hashlib,json

VERSION='belief-query-v1'
INTERVALS=((0,0),(1,1),(2,2),(0,1),(1,2),(0,2))
TOKENS=['PAD','BOS','EOS','THINK','ENDTHINK','BOUNDS','OPEN','ANSWER','PASS','FAIL','UNKNOWN']
TOKENS += ['N'+str(i) for i in range(13)] + ['I'+str(i) for i in range(6)]
TOKENS += ['RESERVED'+str(i) for i in range(len(TOKENS),64)]
TOKEN_ID={name:i for i,name in enumerate(TOKENS)}

def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(obj):return hashlib.sha256(canonical(obj).encode('utf8')).hexdigest()
def file_info(p):
    p=Path(p);return {'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write_json(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def write_rows(p,rows):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix=='.gz':
        with p.open('xb') as base:
            with gzip.GzipFile(filename='',mode='wb',fileobj=base,mtime=0) as f:
                for row in rows:f.write((canonical(row)+'\n').encode('utf8'))
    else:
        with p.open('x',encoding='utf8',newline='\n') as f:
            for row in rows:f.write(canonical(row)+'\n')
def read_rows(p):
    p=Path(p);opener=gzip.open if p.suffix=='.gz' else open
    with opener(p,'rt',encoding='utf8') as f:return [json.loads(x) for x in f if x.strip()]
def unique_rows(rows):
    result={}
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('id'),str) or not row['id'] or row['id'] in result:
            raise ValueError('missing/duplicate/invalid id')
        result[row['id']]=row
    return result
def validate_public(row):
    if not isinstance(row,dict) or set(row)!={'id','version','boxes','total_limit','marked_minimum'}:raise ValueError('public fields')
    if not isinstance(row['id'],str) or not row['id'] or row['version']!=VERSION:raise ValueError('identity/version')
    boxes=row['boxes']
    if not isinstance(boxes,list) or not 1<=len(boxes)<=6:raise ValueError('box count')
    names=set()
    for b in boxes:
        if not isinstance(b,dict) or set(b)!={'name','interval','marked'}:raise ValueError('box fields')
        if not isinstance(b['name'],str) or not b['name'] or b['name'] in names:raise ValueError('box names')
        names.add(b['name'])
        if not isinstance(b['interval'],list) or any(type(x)is not int for x in b['interval']) or tuple(b['interval'])not in INTERVALS:raise ValueError('interval')
        if type(b['marked'])is not bool:raise ValueError('mark')
    if any(type(row[k])is not int or not 0<=row[k]<=2*len(boxes) for k in ['total_limit','marked_minimum']):raise ValueError('threshold')
def validate_world(row,world):
    validate_public(row)
    if not isinstance(world,dict) or set(world)!={'id','values'} or world['id']!=row['id']:raise ValueError('world identity')
    vals=world['values']
    if not isinstance(vals,list) or len(vals)!=len(row['boxes']) or any(type(v)is not int or not b['interval'][0]<=v<=b['interval'][1] for v,b in zip(vals,row['boxes'])):raise ValueError('world values')
def public_hash(row):
    validate_public(row);return digest({k:v for k,v in row.items() if k!='id'})
def world_hash(world):return digest({'values':world['values']})
def family_payload(row):
    validate_public(row)
    return {'boxes':sorted([*b['interval'],b['marked']]for b in row['boxes']),
            'total_limit':row['total_limit'],'marked_minimum':row['marked_minimum']}
def family_hash(row):return digest(family_payload(row))
def validate_policy(policy):
    if not isinstance(policy,dict) or set(policy)!={'strategy','thought_mode','query_budget','total_token_budget','thinking_token_budget'}:raise ValueError('policy fields')
    if policy['strategy']not in ['minimax','ordered','all','guess']:raise ValueError('strategy')
    if policy['thought_mode']not in ['none','bounds']:raise ValueError('thought mode')
    for key,limit in [('query_budget',6),('total_token_budget',256),('thinking_token_budget',64)]:
        if type(policy[key])is not int or not 0<=policy[key]<=limit:raise ValueError('policy budget')

def visible_view(row,intervals,queries,tokens,thinking,policy):
    # This is exactly what the strategy receives; no external id/world/hash.
    return {'intervals':[list(x)for x in intervals], 'marked':[b['marked']for b in row['boxes']],
            'total_limit':row['total_limit'],'marked_minimum':row['marked_minimum'],
            'remaining_queries':policy['query_budget']-queries,
            'remaining_total_tokens':policy['total_token_budget']-tokens,
            'remaining_thinking_tokens':policy['thinking_token_budget']-thinking}
