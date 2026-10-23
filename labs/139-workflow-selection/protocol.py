"""Strict JSON/messages and bounded workflow. The scripted actor sees only retained records."""
import copy,json,hashlib
from common import digest,encoded,text_units,encode

POLICIES=[{'id':mode+'-'+str(retry),'history':mode,'retries':retry} for mode in ['full','window','summary'] for retry in [0,1]]
BUDGET={'tool_calls':4,'rounds':8,'output_units':64,'history_units':128,'max_sequence':256}
def strict_json(raw):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('Duplicate JSON key')
            d[k]=v
        return d
    def constant(_):raise ValueError('Non-finite JSON constant')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
def validate_response(obj):
    if type(obj) is not dict or set(obj)!=set(['status','value','evidence','revision']):raise ValueError('Response fields')
    if obj['status'] not in ['answer','refuse']:raise ValueError('Response status')
    if type(obj['revision']) is not int or obj['revision'] not in [0,1,2]:raise ValueError('Response revision')
    if obj['status']=='answer' and (type(obj['value']) is not int or not -64<=obj['value']<=128):raise ValueError('Answer value')
    if obj['status']=='refuse' and obj['value'] is not None:raise ValueError('Refusal value')
    e=obj['evidence']
    if type(e) is not list or any(type(v) is not str or v not in ['d'+str(i) for i in range(12)] for v in e) or len(set(e))!=len(e):raise ValueError('Evidence IDs')
    return obj
def validate_messages(messages):
    if type(messages) is not list or len(messages)%2:raise ValueError('Incomplete call/result pair')
    seen=set()
    for i in range(0,len(messages),2):
        call,result=messages[i:i+2]
        if type(call) is not dict or set(call)!=set(['role','id','name','arguments']) or call['role']!='assistant' or call['name']!='lookup':raise ValueError('Unknown call')
        if type(call['id']) is not str or call['id'] in seen:raise ValueError('Duplicate call ID')
        seen.add(call['id'])
        if type(call['arguments']) is not dict or set(call['arguments'])!={'id'} or call['arguments']['id'] not in ['d'+str(i) for i in range(12)]:raise ValueError('Call argument')
        if type(result) is not dict or set(result)!=set(['role','tool_call_id','record']) or result['role']!='tool' or result['tool_call_id']!=call['id']:raise ValueError('Mismatched result ID')
        rec=result['record']
        if type(rec) is not dict or set(rec)!=set(['id','kind','item','revision','value','time','source']) or rec['id']!=call['arguments']['id']:raise ValueError('Record fields')
        if rec['kind'] not in ['base','delta','unavailable'] or rec['item'] not in ['target','other']:raise ValueError('Record type')
        if type(rec['revision']) is not int or rec['revision'] not in [1,2] or type(rec['time']) is not int or rec['time'] not in [1,2]:raise ValueError('Record revision/time')
        if type(rec['source']) is not str or rec['source'] not in ['src'+str(i) for i in range(12)]:raise ValueError('Record source')
        if rec['kind']=='unavailable':
            if rec['value'] is not None:raise ValueError('Unavailable value')
        elif type(rec['value']) is not int or not -64<=rec['value']<=128:raise ValueError('Record value')
    return True
def record_tokens(record):
    r=record
    return ['DOC',r['id'],r['kind'],r['item'],'REV',str(r['revision']),'VALUE','NULL' if r['value'] is None else str(r['value']),'TIME',str(r['time']),'SOURCE',r['source'],'END']
def project(task,messages,policy):
    validate_messages(messages)
    if policy not in POLICIES:raise ValueError('Unknown policy')
    pairs=[messages[i:i+2] for i in range(0,len(messages),2)]
    fill={'short':0,'long':30,'reordered':24,'paraphrase':8}[task['view']]
    def units(pair,compact=False):return ['CALL',pair[0]['id'],'RESULT']+record_tokens(pair[1]['record'])+([] if compact else ['FILL']*fill)
    if policy['history']=='window' and sum(len(units(pair)) for pair in pairs)>BUDGET['history_units']:pairs=pairs[-2:]
    tokens=['BOS','QUERY','FUTURE' if task['query']=='future' else 'LATEST' if task['view']=='paraphrase' else 'CURRENT','TARGET','target','OBS']
    for pair in pairs:tokens+=units(pair,policy['history']=='summary')
    tokens+=['ANSWER']
    encode(tokens)
    if len(tokens)>BUDGET['max_sequence']-BUDGET['output_units']:raise ValueError('Context does not reserve response budget')
    return {'records':[copy.deepcopy(pair[1]['record']) for pair in pairs],'tokens':tokens,'visible_pair_ids':[pair[0]['id'] for pair in pairs],
            'summary_scope':'Deterministic record projection retains all source IDs/revisions;no model summary' if policy['history']=='summary' else None}
def scripted_answer(query,records):
    # This function cannot access the world, answer key, candidate score or split.
    refusal=lambda ids,rev:{'status':'refuse','value':None,'evidence':sorted(ids),'revision':rev}
    if query=='future':return refusal([],0)
    target=[r for r in records if r['item']=='target']
    edits=[r for r in target if r['kind']=='delta' and r['revision']==2]
    if len({r['value'] for r in edits})>1:return refusal([r['id'] for r in edits],2)
    base=[r for r in target if r['kind']=='base' and r['revision']==1]
    missing=[r for r in target if r['kind']=='unavailable']
    if missing and edits:return refusal([missing[0]['id'],edits[0]['id']],2)
    if len(base)!=1 or len(edits)!=1:return refusal([],0)
    return {'status':'answer','value':base[0]['value']+edits[0]['value'],'evidence':sorted([base[0]['id'],edits[0]['id']]),'revision':2}
def fault(task_id):return int(hashlib.sha256(('Lab139/format-fault/'+task_id).encode()).hexdigest(),16)%11==0
def score(raw,key):
    try:obj=validate_response(strict_json(raw))
    except (ValueError,TypeError):return {'contract':False,'value':False,'evidence':False,'revision':False,'all':False}
    result={'contract':True,'value':(obj['status'],obj['value'])==(key['status'],key['value']),
            'evidence':set(obj['evidence'])==set(key['evidence']),'revision':obj['revision']==key['revision']}
    result['all']=all(result.values());return result
def initial(task,world,policy):
    if policy not in POLICIES or digest(world)!=task['world_sha256'] or world['world_id']!=task['world_id']:raise ValueError('Input identity')
    return {'schema':'workflow-state-v1','task_sha':digest(task),'world_sha':digest(world),'policy':copy.deepcopy(policy),'messages':[],'attempts':[],'complete':False,'counts':{'tool_calls':0,'rounds':0,'output_units':0}}
def validate_state(state,task,world,policy):
    if type(state) is not dict or set(state)!=set(initial(task,world,policy)):raise ValueError('State fields')
    if state['schema']!='workflow-state-v1' or state['task_sha']!=digest(task) or state['world_sha']!=digest(world) or state['policy']!=policy:raise ValueError('State identity')
    validate_messages(state['messages'])
    n=len(state['messages'])//2;attempts=state['attempts'];counts=state['counts']
    if type(attempts) is not list or len(attempts)>1+policy['retries'] or type(state['complete']) is not bool or n>4:raise ValueError('State bounds')
    for i in range(n):
        a,b=state['messages'][2*i:2*i+2]
        expected=next(r for r in world['documents'] if r['id']==task['plan'][i])
        if a['id']!='c'+str(i) or a['arguments']['id']!=task['plan'][i] or b['record']!=expected:raise ValueError('State history mutation')
    if attempts and n!=4:raise ValueError('Answer before tools')
    output=0
    for i,a in enumerate(attempts):
        if type(a) is not dict or set(a)!=set(['raw','valid','output_units','prompt_sha','prompt_units','visible_pairs']):raise ValueError('Attempt fields')
        raw=a['raw']
        if type(raw) is not str or type(a['valid']) is not bool:raise ValueError('Attempt types')
        projected=project(task,state['messages'],policy)
        expected='{}' if i==0 and fault(task['task_id']) else encoded(scripted_answer(task['query'],projected['records'])).decode().strip()
        if raw!=expected or a['prompt_sha']!=digest(projected['tokens']) or a['prompt_units']!=len(projected['tokens']) or a['visible_pairs']!=projected['visible_pair_ids']:raise ValueError('Attempt mutation')
        try:validate_response(strict_json(raw));valid=True
        except (ValueError,TypeError):valid=False
        if a['valid']!=valid or a['output_units']!=len(text_units(raw)):raise ValueError('Attempt count')
        if i and attempts[i-1]['valid']:raise ValueError('Retry after valid answer')
        output+=a['output_units']
    expected_counts={'tool_calls':n,'rounds':n+len(attempts),'output_units':output}
    if counts!=expected_counts or any(type(x) is not int for x in counts.values()) or any(counts[k]>BUDGET[k] for k in counts):raise ValueError('Budget mutation')
    complete=bool(attempts and (attempts[-1]['valid'] or len(attempts)==1+policy['retries']))
    if state['complete']!=complete:raise ValueError('Completion mutation')
    return True
def advance(state,task,world,policy):
    validate_state(state,task,world,policy)
    if state['complete']:return copy.deepcopy(state)
    s=copy.deepcopy(state);n=s['counts']['tool_calls']
    if n<4:
        doc_id=task['plan'][n];record=copy.deepcopy(next(r for r in world['documents'] if r['id']==doc_id))
        s['messages'] += [{'role':'assistant','id':'c'+str(n),'name':'lookup','arguments':{'id':doc_id}},{'role':'tool','tool_call_id':'c'+str(n),'record':record}]
        s['counts']['tool_calls']+=1
    else:
        projected=project(task,s['messages'],policy)
        raw='{}' if not s['attempts'] and fault(task['task_id']) else encoded(scripted_answer(task['query'],projected['records'])).decode().strip()
        try:validate_response(strict_json(raw));valid=True
        except (ValueError,TypeError):valid=False
        amount=len(text_units(raw));encode(text_units(raw))
        if s['counts']['output_units']+amount>BUDGET['output_units']:raise ValueError('Output budget exhausted')
        s['attempts'].append({'raw':raw,'valid':valid,'output_units':amount,'prompt_sha':digest(projected['tokens']),'prompt_units':len(projected['tokens']),'visible_pairs':projected['visible_pair_ids']})
        s['counts']['output_units']+=amount
        s['complete']=valid or len(s['attempts'])==1+policy['retries']
    s['counts']['rounds']+=1;validate_state(s,task,world,policy);return s
def run(task,world,policy,state=None):
    s=initial(task,world,policy) if state is None else copy.deepcopy(state)
    validate_state(s,task,world,policy)
    while not s['complete']:s=advance(s,task,world,policy)
    return s
