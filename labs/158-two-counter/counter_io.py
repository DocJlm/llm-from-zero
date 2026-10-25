"""Public schema, vocabulary and serialization. No transition, answer or training code."""
import hashlib
import json
import math
from pathlib import Path

VERSION = 'two-counter-v1'
OPS = ('ADD0_1', 'ADD0_3', 'ADD1_1', 'ADD1_3', 'SWAP', 'SUM0')
TOKENS = ('PAD','BOS','EOS','THINK','ENDTHINK','ANSWER','STATE','SEP','REFLECT','ENDREFLECT',
          'INIT','OPS','ENDINPUT','ALIAS0','ALIAS1','BUDGET','UNLIMITED','A','B','X','Y','OUTPUT') + tuple(map(str,range(10))) + OPS
TOKEN_ID = {t:i for i,t in enumerate(TOKENS)}

def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def digest(obj):
    return hashlib.sha256(canonical(obj).encode('utf8')).hexdigest()

def validate_task(task):
    if not isinstance(task,dict) or set(task)!={'id','version','initial','operations','registers'}:
        raise ValueError('task keys')
    if task['version']!=VERSION or not isinstance(task['id'],str) or not task['id']:
        raise ValueError('task identity/version')
    if not isinstance(task['initial'],list) or len(task['initial'])!=2 or any(type(n) is not int or not 0<=n<10 for n in task['initial']):
        raise ValueError('initial digits')
    if not isinstance(task['operations'],list) or not 1<=len(task['operations'])<=64 or any(type(op) is not str or op not in OPS for op in task['operations']):
        raise ValueError('operations')
    if task['registers'] not in [['A','B'],['X','Y']]:
        raise ValueError('register aliases')
    return task

def input_hash(task):
    validate_task(task)
    return digest({k:v for k,v in task.items() if k!='id'})

def family_hash(task):
    validate_task(task)
    return digest({'initial':task['initial'],'operations':task['operations']})

def policy(mode='U',thinking_budget=None,max_new_tokens=128):
    result={'mode':mode,'thinking_budget':thinking_budget,'max_new_tokens':max_new_tokens}
    validate_policy(result)
    return result

def validate_policy(p):
    if not isinstance(p,dict) or set(p)!={'mode','thinking_budget','max_new_tokens'}:
        raise ValueError('policy keys')
    if p['mode'] not in ('U','S','F','H'):
        raise ValueError('policy mode')
    if type(p['max_new_tokens']) is not int or not 0<=p['max_new_tokens']<=256:
        raise ValueError('generation cap must be an integer 0..256')
    b=p['thinking_budget']
    if p['mode'] in ('S','F'):
        if type(b) is not int or not 0<=b<=256:raise ValueError('thinking budget must be an integer 0..256')
    elif b is not None:raise ValueError('U/H have no thinking prompt')
    return p

def prefill_ids(p):
    validate_policy(p)
    return [TOKEN_ID['THINK'],TOKEN_ID['ENDTHINK']] if p['mode']=='S' and p['thinking_budget']==0 else []

def token_ids(names):
    return [TOKEN_ID[t] for t in names]

def token_names(ids):
    if not isinstance(ids,list) or any(type(n) is not int or not 0<=n<len(TOKENS) for n in ids):
        raise ValueError('token ids')
    return [TOKENS[n] for n in ids]

def encode_input(task,p):
    validate_task(task);validate_policy(p)
    b=['UNLIMITED'] if p['thinking_budget'] is None else list(str(p['thinking_budget']))
    names=['BOS','ALIAS0',task['registers'][0],'ALIAS1',task['registers'][1],
           'INIT',str(task['initial'][0]),str(task['initial'][1]),'OPS',*task['operations'],'SEP','BUDGET',*b,'ENDINPUT','OUTPUT']
    ids=token_ids(names)+prefill_ids(p)
    if len(ids)>256:raise ValueError('input exceeds registered 256-token bound')
    return ids

def validate_event(event,seq):
    if not isinstance(event,dict) or not {'seq','kind','token_id'}<=set(event) or set(event)-{'seq','kind','token_id','logprob'}:
        raise ValueError('event keys')
    if type(event['seq']) is not int or event['seq']!=seq:raise ValueError('event sequence')
    if event['kind'] not in ('prefill','generated','forced'):raise ValueError('event kind')
    n=event['token_id']
    if type(n) is not int or not 0<=n<len(TOKENS):raise ValueError('event token id')
    if 'logprob' in event:
        value=event['logprob']
        if event['kind']!='generated':raise ValueError('non-generated events cannot carry logprob')
        if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or value>0):raise ValueError('logprob')
    return event

def unique_tasks(rows):
    result={}
    for task in rows:
        validate_task(task)
        if task['id'] in result:raise ValueError('duplicate input id')
        result[task['id']]=task
    if not result:raise ValueError('empty denominator')
    return result

def read_jsonl(path):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    rows=[]
    for number,line in enumerate(Path(path).read_text(encoding='utf8').splitlines(),1):
        if not line.strip():raise ValueError('blank row '+str(number))
        rows.append(json.loads(line,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x))))
    return rows

def write_json(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def write_jsonl(path,rows):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(canonical(row)+'\n')
