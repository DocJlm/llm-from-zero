"""Original teacher-forced request states, independent of model generation."""
import hashlib
import json
from pathlib import Path
from task_data import TOKEN,VOCAB,worlds,prompt,teacher,json_bytes

TEMPLATE = 'lab138-v1:short;WORK;observation+RECHECK;rewrite;response-mask-explicit'
TEMPLATE_SHA = hashlib.sha256(TEMPLATE.encode()).hexdigest()
TOKENIZER_REVISION = 'lab137-character-v1'

def make_requests():
    selected = [w for w in worlds() if w['split']=='SFT'][:128]
    requests = []
    for w in selected:
        a,b,wid = w['a'],w['b'],w['world_id']
        q = prompt(a,b)
        long = teacher(a,b,True)
        split = long.index(TOKEN['RECHECK'])
        first,remainder = long[:split],long[split:]
        observation = [TOKEN['RECHECK'],*[TOKEN[c] for c in str(a+b)],TOKEN['SEP']]
        call_id = wid+':sum'
        specs = [
            ('short',q,teacher(a,b),None,'initial',[],[]),
            ('long-first',q,first,None,'initial',[],[]),
            ('after-observation',q+first+observation,remainder,wid+':long-first','initial',
             [{'id':call_id,'name':'sum','arguments':{'a':a,'b':b}}],
             [{'tool_call_id':call_id,'value':a+b}]),
            ('rewrite',prompt(a,b,swap=True)+[TOKEN['RECHECK']],teacher(a,b),wid+':after-observation','rewrite',[],[]),
        ]
        for kind,p,r,parent,epoch,calls,results in specs:
            full = p+r
            requests.append({'world_id':wid,'request_id':wid+':'+kind,'kind':kind,
                'parent_request_id':parent,'context_epoch':wid+':'+epoch,
                'prompt_ids':p,'response_ids':r,'input_ids':full,
                'position_ids':list(range(len(full))),
                'ancestor_indices':[list(range(i+1)) for i in range(len(full))],
                'response_mask':[False]*len(p)+[True]*len(r),'sample_weight':0.25,
                'model_version':'random-toy-v0','template_sha256':TEMPLATE_SHA,
                'tokenizer_revision':TOKENIZER_REVISION,'conversion_version':'lab138-v1',
                'tool_calls':calls,'tool_results':results,'origin':'synthetic_teacher_not_model_rollout'})
    return selected,requests

def validate_record(r):
    p,c,x = r['prompt_ids'],r['response_ids'],r['input_ids']
    if not p or not c or len(x)>64 or len(c)>32 or x!=p+c:
        raise ValueError('inconsistent actual prompt/completion or length')
    if any(type(i) is not int or not 0<=i<len(VOCAB) for i in x):
        raise ValueError('token ID must be vocabulary integer, not bool')
    pos=r['position_ids'];anc=r['ancestor_indices'];mask=r['response_mask']
    if len(pos)!=len(x) or any(type(i) is not int or not 0<=i<64 for i in pos):
        raise ValueError('invalid position IDs')
    if len(anc)!=len(x):raise ValueError('invalid ancestor count')
    for i,parents in enumerate(anc):
        if not isinstance(parents,list) or not parents or parents[-1]!=i or parents!=sorted(set(parents)):
            raise ValueError('ancestors must be sorted unique and include self')
        if any(type(j) is not int or not 0<=j<=i for j in parents):
            raise ValueError('foreign/future ancestor')
    if any(type(v) is not bool for v in mask) or mask!=[False]*len(p)+[True]*len(c):
        raise ValueError('response mask must follow captured boundary, not token ID')
    if type(r['sample_weight']) is not float or r['sample_weight']!=0.25:
        raise ValueError('four requests each require weight1/4')
    for key in ['world_id','request_id','context_epoch','model_version','template_sha256','tokenizer_revision','conversion_version']:
        if not isinstance(r[key],str) or not r[key]:raise ValueError('missing version or identity')
    calls={}
    for call in r['tool_calls']:
        if set(call)!={'id','name','arguments'} or call['name']!='sum' or not isinstance(call['id'],str) or not call['id'] or call['id'] in calls:
            raise ValueError('invalid/duplicate tool call')
        args=call['arguments']
        if not isinstance(args,dict) or set(args)!={'a','b'} or any(type(v) is not int or not 0<=v<=99 for v in args.values()):
            raise ValueError('sum arguments require exactly integer a,b in0..99')
        calls[call['id']]=args['a']+args['b']
    seen=set()
    for result in r['tool_results']:
        if set(result)!={'tool_call_id','value'}:raise ValueError('unknown result field')
        key=result['tool_call_id']
        if key not in calls or key in seen or type(result['value']) is not int or result['value']!=calls[key]:
            raise ValueError('unmatched/duplicate/incorrect tool result')
        seen.add(key)
    if seen!=set(calls):raise ValueError('missing tool result')

def validate_requests(rows,canonical=False):
    if not rows:raise ValueError('empty requests')
    ids={};groups={}
    for r in rows:
        validate_record(r)
        if r['request_id'] in ids:raise ValueError('duplicate request ID')
        ids[r['request_id']]=r;groups.setdefault(r['world_id'],[]).append(r)
    for group in groups.values():
        if len(group)!=4:raise ValueError('incomplete world group')
    for r in rows:
        parent=r['parent_request_id']
        if parent is not None and (parent not in ids or ids[parent]['world_id']!=r['world_id']):
            raise ValueError('unknown/foreign parent request')
        visited={r['request_id']}
        while parent is not None:
            if parent in visited:raise ValueError('request parent cycle')
            visited.add(parent);parent=ids[parent]['parent_request_id']
    if canonical:
        _,expected=make_requests()
        if json_bytes(rows)!=json_bytes(expected):raise ValueError('canonical generation/world split mismatch')
    return groups

def dataset_payloads():
    selected,rows=make_requests();validate_requests(rows,canonical=True)
    return {'worlds.jsonl':b''.join(json_bytes(w) for w in selected),
            'requests.jsonl':b''.join(json_bytes(r) for r in rows),
            'vocabulary.json':json_bytes(VOCAB)}

def load_dataset(directory):
    directory=Path(directory);manifest=json.loads((directory/'MANIFEST.json').read_bytes())
    expected=dataset_payloads()
    if {x['path'] for x in manifest['files']}!=set(expected) or len(manifest['files'])!=3:
        raise ValueError('manifest members differ')
    for item in manifest['files']:
        # Fixed allowlist above prevents path traversal before opening members.
        actual=(directory/item['path']).read_bytes()
        if len(actual)!=item['bytes'] or hashlib.sha256(actual).hexdigest()!=item['sha256']:
            raise ValueError('member digest mismatch')
        if actual!=expected[item['path']]:raise ValueError('member differs from canonical data even with recomputed SHA')
    rows=[json.loads(line) for line in (directory/'requests.jsonl').read_bytes().splitlines()]
    validate_requests(rows,canonical=True)
    return rows

def data_sha(rows):return hashlib.sha256(json_bytes(rows)).hexdigest()
