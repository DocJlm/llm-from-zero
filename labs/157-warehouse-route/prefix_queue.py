"""Resumable actual neural sampling across frozen, genuine policy versions.

No trainer, environment, solver, truth or grader imports. This is sequential CPU
snapshot replay, not concurrent learning or an unbiased off-policy correction.
"""
from pathlib import Path
from collections import Counter
import ctypes,hashlib,json,math,os,platform,time
import torch
from neural_model import ACTIONS,BOS,encode_task,pad,log_distribution,support
from neural_infer import load_model
from neural_state import atomic_json,save_state,load_state,tree_hash,replace_with_retry
from route_io import canonical_json,content_hash,read_jsonl,unique_tasks

HERE=Path(__file__).resolve().parent
SOURCES=['prefix_queue.py','prefix_queue_cli.py','neural_model.py','neural_infer.py','neural_state.py','route_io.py']


class QueueBusy(RuntimeError):pass


class Lease:
    """OS byte lock; file presence alone is never interpreted as a live owner."""
    def __init__(self,path):self.path=Path(path);self.file=None
    def __enter__(self):
        self.file=self.path.open('a+b');self.file.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:self.file.close();raise QueueBusy('queue has an active OS lock') from exc
        return self
    def __exit__(self,*args):
        try:
            self.file.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_UN)
        finally:self.file.close()


def file_hash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def policies(path):
    path=Path(path);manifest=json.loads(path.read_text(encoding='utf8'));known={}
    if manifest['format']!='warehouse-policy-lineage-v1':raise ValueError('policy manifest version')
    for row in manifest['policies']:
        v=row['version'];name=row['file']
        if type(v) is not int or v<0 or v in known or row['actual_PPO_updates']!=v or Path(name).name!=name:raise ValueError('policy identity')
        if file_hash(path.parent/name)!=row['sha256']:raise ValueError('policy file changed')
        known[v]=row
    schedule=manifest['schedule']
    if not schedule or schedule[0]['at_event']!=0:raise ValueError('schedule must start at event0')
    prior=-1;version=-1
    for row in schedule:
        if type(row['at_event']) is not int or row['at_event']<=prior or row['version'] not in known or row['version']<version:raise ValueError('schedule order')
        prior,version=row['at_event'],row['version']
    if type(manifest['max_staleness']) is not int or manifest['max_staleness']<0 or type(manifest['seed']) is not int:raise ValueError('queue sampling configuration')
    return manifest,known


def version_at(manifest,event_count):
    return [r['version'] for r in manifest['schedule'] if r['at_event']<=event_count][-1]


def validate_state(state,tasks,signature,known):
    if state.get('format')!='warehouse-prefix-queue-v1' or state['signature']!=signature:raise ValueError('queue source/model/input/runtime/config mismatch')
    if len(state['rows'])!=len(tasks) or not 0<=state['cursor']<len(tasks):raise ValueError('queue row/cursor')
    events=state['events']
    if [e['index'] for e in events]!=list(range(len(events))):raise ValueError('queue event sequence')
    for e in events:
        if e['kind'] not in ('token','error') or type(e['task_index']) is not int or not 0<=e['task_index']<len(tasks):raise ValueError('event type/task index')
        if e['version']!=version_at(signature['policy_manifest'],e['index']):raise ValueError('event schedule version')
    for index,(task,row) in enumerate(zip(tasks,state['rows'])):
        if row['id']!=task['id'] or row['input_hash']!=content_hash(task) or row['status'] not in ('pending','stop','budget','error'):raise ValueError('queue response identity/state')
        segments=[row['tokens']]+[d['tokens'] for d in row['discarded']]
        for tokens in segments:
            if len(tokens)>task['max_actions']:raise ValueError('prefix budget')
            for t in tokens:
                if t['action'] not in task['nodes']+['STOP'] or t['version'] not in known or not math.isfinite(t['logprob']) or t['logprob']>1e-6:raise ValueError('token policy record')
            if any(t['action']=='STOP' for t in tokens[:-1]):raise ValueError('token after STOP')
        tokens=row['tokens'];ended=bool(tokens and tokens[-1]['action']=='STOP')
        if row['status']=='stop' and not ended:raise ValueError('stop state')
        if row['status']=='budget' and (ended or len(tokens)!=task['max_actions']):raise ValueError('budget state')
        if row['status']=='pending' and (ended or len(tokens)>=task['max_actions']):raise ValueError('pending state')
        count=sum(len(x) for x in segments)
        if count!=sum(e['task_index']==index and e['kind']=='token' for e in events):raise ValueError('event/token accounting')
    if state['cost']['generated_tokens']!=sum(e['kind']=='token' for e in events):raise ValueError('generated-token accounting')


def outputs(state,tasks,manifest):
    current=version_at(manifest,len(state['events']));responses=[];details=[];retained=0;rejected=0;discarded=0
    for task,row in zip(tasks,state['rows']):
        age=current-min((x['version'] for x in row['tokens']),default=current)
        eligible=row['status'] in ('stop','budget') and age<=manifest['max_staleness']
        n=len(row['tokens']);retained+=n if eligible else 0;rejected+=n if row['status']!='pending' and not eligible else 0
        discarded+=sum(len(d['tokens']) for d in row['discarded'])
        responses.append({'id':task['id'],'input_hash':content_hash(task),'status':'ok' if row['status'] in ('stop','budget') else row['status'],
                          'actions':[t['action'] for t in row['tokens']]})
        details.append({'id':task['id'],'status':row['status'],'age_at_consumer_version':age,'eligible_for_training':eligible,
                        'eligibility_reason':'eligible' if eligible else ('stale_final' if age>manifest['max_staleness'] else row['status']),
                        'tokens':row['tokens'],'discarded':row['discarded'],'error':row.get('error')})
    summary={'input_rows':len(tasks),'completed_rows':sum(r['status']!='pending' for r in state['rows']),
      'complete':all(r['status']!='pending' for r in state['rows']),'consumer_version':current,'cost_committed':state['cost'],
      'eligible_final_tokens':retained,'rejected_final_tokens':rejected,'discarded_prefix_tokens':discarded,
      'pending_tokens':sum(len(r['tokens']) for r in state['rows'] if r['status']=='pending'),
      'qualification':'Eligibility is a chosen staleness rule, not a proof of unbiased off-policy training.'}
    assert retained+rejected+discarded+summary['pending_tokens']==state['cost']['generated_tokens']
    return responses,details,summary


def terminate_this_worker():
    if os.name=='nt':
        dll=ctypes.WinDLL('kernel32',use_last_error=True);dll.GetCurrentProcess.restype=ctypes.c_void_p
        dll.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint];dll.TerminateProcess.restype=ctypes.c_int
        if not dll.TerminateProcess(dll.GetCurrentProcess(),86):raise ctypes.WinError(ctypes.get_last_error())
        raise RuntimeError('self-termination unexpectedly returned')
    os._exit(86)


def run_queue(manifest_path,input_path,out,max_events=None,fault_event=None):
    started=time.perf_counter();out=Path(out);manifest_path=Path(manifest_path);manifest,known=policies(manifest_path)
    tasks=read_jsonl(input_path);unique_tasks(tasks)
    if max_events is not None and (type(max_events) is not int or max_events<0):raise ValueError('invocation event budget')
    if fault_event is not None and (type(fault_event) is not int or fault_event<1):raise ValueError('fault event')
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    signature={'policy_manifest':manifest,'inputs_sha256':file_hash(input_path),'sources':{n:file_hash(HERE/n) for n in SOURCES},
               'runtime':{'torch':str(torch.__version__),'python':platform.python_version(),'threads':2,'device':'cpu','dtype':'float32'}}
    out.mkdir(parents=True,exist_ok=True)
    with Lease(out/'queue.lock'):
        checkpoint=out/'state.pt';rng=torch.Generator().manual_seed(manifest['seed'])
        if checkpoint.exists():
            state=load_state(checkpoint);validate_state(state,tasks,signature,known);rng.set_state(state['rng'])
        else:
            if {p.name for p in out.iterdir()}-{'queue.lock'}:raise ValueError('nonempty output without committed state')
            state={'format':'warehouse-prefix-queue-v1','signature':signature,'cursor':0,'rng':rng.get_state(),'events':[],
              'cost':{'generated_tokens':0},'rows':[{'id':t['id'],'input_hash':content_hash(t),'tokens':[],'discarded':[],'status':'pending'} for t in tasks]}
            save_state(checkpoint,state)
        atomic_json(out/'worker.json',{'pid':os.getpid(),'parent_pid':os.getppid(),'phase':'running','evidence_only_not_a_liveness_assertion':True})
        models={};new_calls=Counter();new_events=0
        while any(r['status']=='pending' for r in state['rows']) and (max_events is None or new_events<max_events):
            idx=state['cursor']
            while state['rows'][idx]['status']!='pending':idx=(idx+1)%len(tasks)
            task=tasks[idx];row=state['rows'][idx];event_index=len(state['events']);version=version_at(manifest,event_index)
            if row['tokens'] and version-min(t['version'] for t in row['tokens'])>manifest['max_staleness']:
                row['discarded'].append({'reason':'stale_prefix','consumer_version':version,'tokens':row['tokens']});row['tokens']=[]
            if version not in models:
                model,bundle=load_model(manifest_path.parent/known[version]['file'])
                if bundle['model_hash']!=known[version]['model_hash'] or bundle['policy_update']!=version:raise ValueError('policy metadata mismatch')
                models[version]=model
            model=models[version];before=Counter(model.calls)
            try:
                prefix=[BOS]+[ACTIONS.index(t['action']) for t in row['tokens']]
                with torch.no_grad():
                    src=pad([encode_task(task)],0);logits=model(src,torch.tensor([prefix]));lp=log_distribution(logits,[task])[0,-1]
                    if not bool(torch.isfinite(lp[support([task])[0]]).all()):raise ValueError('non-finite generation probability')
                    token=int(torch.multinomial(lp.exp(),1,generator=rng))
                record={'action':ACTIONS[token],'version':version,'logprob':float(lp[token])};row['tokens'].append(record)
                row['status']='stop' if token==10 else ('budget' if len(row['tokens'])==task['max_actions'] else 'pending')
                event={'index':event_index,'task_index':idx,'kind':'token',**record};state['cost']['generated_tokens']+=1
            except (ValueError,RuntimeError) as exc:
                row['status']='error';row['error']={'type':type(exc).__name__,'message':str(exc)}
                event={'index':event_index,'task_index':idx,'kind':'error','version':version,'error':row['error']}
            delta=Counter(model.calls)-before;new_calls.update(delta)
            for k,v in delta.items():state['cost'][k]=state['cost'].get(k,0)+v
            state['events'].append(event);state['cursor']=(idx+1)%len(tasks);state['rng']=rng.get_state();new_events+=1
            if fault_event==len(state['events']):
                atomic_json(out/'fault.json',{'worker_pid':os.getpid(),'parent_pid':os.getppid(),'computed_event':event,
                     'committed_events_before_fault':event_index,'uncommitted_model_calls':dict(delta),'uncommitted_tokens':int(event['kind']=='token'),
                     'candidate_state_hash':tree_hash(state),'termination':'self TerminateProcess on Windows; exit86'})
                # The harness opens a query/synchronization handle to this actual
                # worker before allowing self-termination (not merely its launcher).
                deadline=time.monotonic()+30
                while True:
                    if time.monotonic()>deadline:raise RuntimeError('fault harness gate timed out')
                    try:
                        gate=json.loads((out/'terminate.ready').read_text(encoding='utf8'));break
                    except (FileNotFoundError,PermissionError):time.sleep(.01)
                if gate!={'worker_pid':os.getpid(),'event_index':event_index}:raise ValueError('fault gate identity')
                terminate_this_worker()
            save_state(checkpoint,state)
        validate_state(state,tasks,signature,known);responses,details,summary=outputs(state,tasks,manifest)
        temp=out/'responses.jsonl.tmp';temp.write_text(''.join(canonical_json(r)+'\n' for r in responses),encoding='utf8',newline='\n');replace_with_retry(temp,out/'responses.jsonl')
        atomic_json(out/'details.json',details);atomic_json(out/'summary.json',summary)
        invocation={'new_events':new_events,'new_model_calls':dict(new_calls),'models_loaded':sorted(models),
                    'seconds_this_invocation':time.perf_counter()-started,'summary':summary,'actual_worker_pid':os.getpid()}
        folder=out/'invocations';folder.mkdir(exist_ok=True);number=max([int(p.stem) for p in folder.glob('*.json')],default=-1)+1
        atomic_json(folder/f'{number:06d}.json',invocation);atomic_json(out/'worker.json',{'pid':os.getpid(),'phase':'returned','evidence_only_not_a_liveness_assertion':True})
        return invocation
