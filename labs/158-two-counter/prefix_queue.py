"""Fixed-weight greedy neural queue. No truth, scorer, trainer or script-oracle imports."""
from pathlib import Path
import copy,hashlib,json,os,platform,time,uuid
import torch
from counter_io import canonical,digest,read_jsonl,validate_task,validate_policy,input_hash,encode_input,prefill_ids
from neural_infer import load_export,NeuralProducer
from neural_state import atomic_json,replace_with_retry
from queue_control import Flow

HERE=Path(__file__).resolve().parent
SOURCES=['prefix_queue.py','prefix_queue_cli.py','queue_control.py','counter_io.py','budget_controller.py','neural_model.py','neural_infer.py','neural_state.py']
EMPTY_CHAIN='0'*64

def file_hash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_json(p):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(Path(p).read_text(encoding='utf8'),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def save_checkpoint(path,state):atomic_json(path,{'payload':state,'sha256':digest(state)})
def load_checkpoint(path):
    item=load_json(path)
    if set(item)!={'payload','sha256'} or digest(item['payload'])!=item['sha256']:raise ValueError('checkpoint integrity')
    return item['payload']

class Lease:
    def __init__(self,path):self.path=Path(path)
    def __enter__(self):
        self.f=self.path.open('a+b');self.f.seek(0,2)
        if not self.f.tell():self.f.write(b'0');self.f.flush()
        self.f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt;msvcrt.locking(self.f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl;fcntl.flock(self.f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.f.close();raise RuntimeError('queue busy: OS lease held')
        return self
    def __exit__(self,*args):
        self.f.seek(0)
        if os.name=='nt':
            import msvcrt;msvcrt.locking(self.f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl;fcntl.flock(self.f.fileno(),fcntl.LOCK_UN)
        self.f.close()

def requests(path):
    rows=read_jsonl(path);ids=set();pairs=set();known={}
    if not rows:raise ValueError('empty request denominator')
    for r in rows:
        if not isinstance(r,dict) or set(r)!={'request_id','task','policy'} or not isinstance(r['request_id'],str) or not r['request_id'] or r['request_id'] in ids:raise ValueError('request identity')
        validate_task(r['task']);validate_policy(r['policy']);identity=r['task']['id'];content=input_hash(r['task']);pair=(identity,digest(r['policy']))
        if pair in pairs or identity in known and known[identity]!=content:raise ValueError('duplicate task/condition or inconsistent task id')
        known[identity]=content;ids.add(r['request_id']);pairs.add(pair)
    return rows

def signature(model_path,request_path):
    return {'model_file_sha256':file_hash(model_path),'requests_file_sha256':file_hash(request_path),'sources':{n:file_hash(HERE/n) for n in SOURCES},
            'runtime':{'torch':str(torch.__version__),'python':platform.python_version(),'threads':1,'device':'cpu','dtype':'float32'},'decoding':'greedy-no-sampling-rng'}
def result_path(out,index):return Path(out)/'rows'/('%06d.json'%index)
def chain_next(chain,row):return digest({'previous':chain,'record':row})
def response_for(request,flow,reason,error=None):
    response={'id':request['task']['id'],'input_hash':input_hash(request['task']),'policy':request['policy'],'source_kind':'neural','stop_reason':reason,'events':flow.events}
    if error is not None:response['error']=error
    return {'request_id':request['request_id'],'response':response}

def validate_state(s,rows,locked,out):
    if set(s)!={'format','signature','cursor','transactions','current','logical_cost','runtime_cost','output_chain','migrations'} or s['format']!='two-counter-prefix-queue-v1' or s['signature']!=locked:raise ValueError('queue signature/schema')
    if type(s['cursor']) is not int or not 0<=s['cursor']<=len(rows) or type(s['transactions']) is not int or s['transactions']<0:raise ValueError('queue cursor')
    logical={'generated_tokens':0,'forced_tokens':0,'prefill_tokens':0};transactions=0;chain=EMPTY_CHAIN
    for index in range(s['cursor']):
        record=load_json(result_path(out,index));request=rows[index];r=record['response']
        if set(record)!={'request_id','response'} or record['request_id']!=request['request_id'] or r['id']!=request['task']['id'] or r['input_hash']!=input_hash(request['task']) or r['policy']!=request['policy'] or r['source_kind']!='neural':raise ValueError('completed response identity')
        if set(r)-{'id','input_hash','policy','source_kind','stop_reason','events','error'}:raise ValueError('response fields')
        f=Flow(request['policy'],r['events'],allow_error_tail=r['stop_reason']=='error')
        if r['stop_reason']=='error':
            if not isinstance(r.get('error'),str) or not r['error'] or f.terminal() is not None:raise ValueError('error row')
        elif r['stop_reason']!=f.terminal() or r['stop_reason'] not in ('eos','max_new_tokens'):raise ValueError('completed stop reason')
        for k,v in f.counts().items():logical[k]+=v
        transactions+=f.generated+int(r['stop_reason']=='error' or f.generated==0);chain=chain_next(chain,record)
    if s['current'] is not None:
        if s['cursor']==len(rows) or set(s['current'])!={'request_id','events'} or s['current']['request_id']!=rows[s['cursor']]['request_id']:raise ValueError('pending request')
        f=Flow(rows[s['cursor']]['policy'],s['current']['events'])
        if f.terminal() is not None or f.generated==0:raise ValueError('pending termination state')
        for k,v in f.counts().items():logical[k]+=v
        transactions+=f.generated
    if s['logical_cost']!=logical or s['transactions']!=transactions or s['output_chain']!=chain:raise ValueError('queue logical ledger/chain')
    cost=s['runtime_cost']
    if set(cost)!={'forward_calls','input_token_positions','prefix_recompute_positions','model_loads'} or any(type(v) is not int or v<0 for v in cost.values()):raise ValueError('runtime ledger')
    if cost['forward_calls']<logical['generated_tokens'] or cost['input_token_positions']<cost['forward_calls'] or cost['prefix_recompute_positions']>cost['input_token_positions']:raise ValueError('runtime ledger bounds')
    rowdir=Path(out)/'rows'
    if rowdir.exists():
        allowed={('%06d.json'%i) for i in range(s['cursor']+int(s['cursor']<len(rows)))}
        if any(p.name not in allowed and not p.name.endswith('.tmp') for p in rowdir.iterdir()):raise ValueError('unexpected future output')
    return s

def preserve_orphan(out,s):
    orphan=result_path(out,s['cursor'])
    if orphan.exists():
        raw=orphan.read_bytes();target=Path(out)/'orphans'/(hashlib.sha256(raw).hexdigest()+'.json');target.parent.mkdir(exist_ok=True)
        if target.exists():
            if target.read_bytes()!=raw:raise ValueError('orphan hash collision')
        else:target.write_bytes(raw)
        return {'file':orphan.name,'sha256':hashlib.sha256(raw).hexdigest(),'reason':'response existed beyond committed cursor; retained before recomputing'}
    return None

def publish(out,s,rows):
    records=[load_json(result_path(out,i)) for i in range(s['cursor'])]
    p=Path(out)/'responses.jsonl';tmp=p.with_name(p.name+'.tmp');tmp.write_text(''.join(canonical(r)+'\n' for r in records),encoding='utf8',newline='\n');replace_with_retry(tmp,p)
    summary={'complete':s['cursor']==len(rows),'registered_requests':len(rows),'completed_requests':s['cursor'],'pending_requests':len(rows)-s['cursor'],
             'transactions':s['transactions'],'logical_cost':s['logical_cost'],'runtime_cost_committed':s['runtime_cost'],'output_chain':s['output_chain'],
             'KV_persisted':False,'pending_prefix_generated':sum(e['kind']=='generated' for e in s['current']['events']) if s['current'] else 0}
    atomic_json(Path(out)/'summary.json',summary);return summary

def run_queue(model_path,request_path,out,max_transactions=None,fault_after_response=False):
    if max_transactions is not None and (type(max_transactions) is not int or max_transactions<0):raise ValueError('transaction budget')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True);rows=requests(request_path);locked=signature(model_path,request_path);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with Lease(out/'queue.lock'):
        checkpoint=out/'state.json'
        if checkpoint.exists():s=validate_state(load_checkpoint(checkpoint),rows,locked,out)
        else:
            if {p.name for p in out.iterdir()}-{'queue.lock'}:raise ValueError('nonempty queue without checkpoint')
            s={'format':'two-counter-prefix-queue-v1','signature':locked,'cursor':0,'transactions':0,'current':None,
               'logical_cost':{'generated_tokens':0,'forced_tokens':0,'prefill_tokens':0},'runtime_cost':{'forward_calls':0,'input_token_positions':0,'prefix_recompute_positions':0,'model_loads':0},'output_chain':EMPTY_CHAIN,'migrations':[]}
            save_checkpoint(checkpoint,s)
        orphan=preserve_orphan(out,s) if s['cursor']<len(rows) else None
        before_cost=dict(s['runtime_cost']);before_logical=dict(s['logical_cost']);start_transactions=s['transactions'];model=None;producer=None;producer_index=None
        while s['cursor']<len(rows) and (max_transactions is None or s['transactions']-start_transactions<max_transactions):
            request=rows[s['cursor']];f=Flow(request['policy'],s['current']['events'] if s['current'] else None)
            old_counts=f.counts() if s['current'] else {'generated_tokens':0,'forced_tokens':0,'prefill_tokens':0}
            candidate=copy.deepcopy(s);reason=f.terminal();error=None;delta={'forward_calls':0,'input_token_positions':0,'prefix_recompute_positions':0,'model_loads':0}
            if reason is None:
                if model is None:model,_=load_export(model_path);delta['model_loads']=1
                cold=producer_index!=s['cursor']
                if cold:producer=NeuralProducer(model,request['task'],request['policy'],True);producer_index=s['cursor']
                # A cold resumed prefix had already been consumed through the token before its last generated token.
                if cold and f.generated:
                    base=len(encode_input(request['task'],request['policy']))-len(prefill_ids(request['policy']))
                    delta['prefix_recompute_positions']=base+len(f.events)-1
                for token in f.forced_next():f.append('forced',token)
                before=dict(model.work)
                try:
                    token=producer(tuple(e['token_id'] for e in f.events));f.append('generated',token,producer.draws[-1]['logprob']);reason=f.terminal()
                except (ValueError,RuntimeError) as exc:reason='error';error=type(exc).__name__+': '+str(exc)
                for key in ['forward_calls','input_token_positions']:delta[key]=model.work[key]-before[key]
            for key,value in f.counts().items():candidate['logical_cost'][key]+=value-old_counts[key]
            for key,value in delta.items():candidate['runtime_cost'][key]+=value
            candidate['transactions']+=1
            if reason is None:candidate['current']={'request_id':request['request_id'],'events':f.events}
            else:
                record=response_for(request,f,reason,error);path=result_path(out,s['cursor']);path.parent.mkdir(exist_ok=True);atomic_json(path,record)
                candidate['cursor']+=1;candidate['current']=None;candidate['output_chain']=chain_next(s['output_chain'],record)
                if fault_after_response:
                    atomic_json(out/'fault-ready.json',{'worker_pid':os.getpid(),'parent_pid':os.getppid(),'request_id':request['request_id'],'committed_transactions':s['transactions'],
                       'candidate_transactions':candidate['transactions'],'uncommitted_work_delta':delta,'uncommitted_generated_tokens':f.generated-old_counts['generated_tokens'],
                       'candidate_state_hash':digest(candidate),'response_written_before_state_commit':True,'invocation_work_through_fault':{k:candidate['runtime_cost'][k]-before_cost[k] for k in before_cost}})
                    deadline=time.monotonic()+45
                    while time.monotonic()<deadline:time.sleep(.05)
                    raise RuntimeError('fault observer did not terminate worker within 45 seconds')
            save_checkpoint(checkpoint,candidate);s=candidate
        validate_state(s,rows,locked,out);summary=publish(out,s,rows)
        invocation={'new_transactions':s['transactions']-start_transactions,'new_logical_cost':{k:s['logical_cost'][k]-before_logical[k] for k in before_logical},
          'new_runtime_cost':{k:s['runtime_cost'][k]-before_cost[k] for k in before_cost},'orphan_preserved':orphan,'complete':summary['complete'],'worker_pid':os.getpid(),'state_hash':digest(s)}
        invocations=out/'invocations';invocations.mkdir(exist_ok=True);atomic_json(invocations/(uuid.uuid4().hex+'.json'),invocation)
        return invocation

def relocate(old_out,old_requests,new_requests,model_path,new_out):
    """Clone committed state, allowing ID-only changes after verifying all input content and policies."""
    import shutil
    old_out=Path(old_out);new_out=Path(new_out);a=requests(old_requests);b=requests(new_requests)
    if len(a)!=len(b):raise ValueError('migration row count')
    for x,y in zip(a,b):
        if input_hash(x['task'])!=input_hash(y['task']) or x['policy']!=y['policy']:raise ValueError('migration permits ID-only changes')
    with Lease(old_out/'queue.lock'):
        s=validate_state(load_checkpoint(old_out/'state.json'),a,signature(model_path,old_requests),old_out);new_out.mkdir(parents=True,exist_ok=False)
        chain=EMPTY_CHAIN
        for i in range(s['cursor']):
            record=load_json(result_path(old_out,i));record['request_id']=b[i]['request_id'];record['response']['id']=b[i]['task']['id']
            p=result_path(new_out,i);p.parent.mkdir(exist_ok=True);atomic_json(p,record);chain=chain_next(chain,record)
        new=copy.deepcopy(s);new['signature']=signature(model_path,new_requests);new['output_chain']=chain
        if new['current']:new['current']['request_id']=b[new['cursor']]['request_id']
        new['migrations'].append({'old_requests_sha256':s['signature']['requests_file_sha256'],'new_requests_sha256':new['signature']['requests_file_sha256'],'ID_only':True})
        save_checkpoint(new_out/'state.json',new);validate_state(new,b,new['signature'],new_out);publish(new_out,new,b)
        return {'copied_completed':s['cursor'],'copied_partial_tokens':sum(e['kind']=='generated' for e in s['current']['events']) if s['current'] else 0,'new_model_calls':0}
