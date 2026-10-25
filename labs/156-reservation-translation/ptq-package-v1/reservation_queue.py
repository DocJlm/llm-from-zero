"""Resumable input-only CPU inference. Committed shards, not a cursor, are authoritative."""
from collections import Counter
from pathlib import Path
import hashlib,json,os,platform,time
import torch
from reservation_io import read_jsonl,validate_input
from reservation_infer import load_bundle,translate

HERE=Path(__file__).resolve().parent
SOURCES=['reservation_queue.py','queue_cli.py','reservation_model.py','reservation_io.py','reservation_infer.py','protocol_contract.py']
def digest_bytes(value):return hashlib.sha256(value).hexdigest()
def file_digest(path):return digest_bytes(Path(path).read_bytes())
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def seal(payload):return {'sha256':digest_bytes(canonical(payload).encode()),'payload':payload}
def unseal(path):
    item=json.loads(Path(path).read_text('utf8'))
    if set(item)!={'sha256','payload'} or item['sha256']!=digest_bytes(canonical(item['payload']).encode()):raise ValueError('committed record digest mismatch: '+str(path))
    return item['payload']
def atomic_json(path,value):
    temp=path.with_name(path.name+'.tmp');temp.write_text(canonical(value)+'\n',encoding='utf8',newline='\n');os.replace(temp,path)
def atomic_rows(path,rows):
    temp=path.with_name(path.name+'.tmp')
    with temp.open('w',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(canonical(row)+'\n')
    os.replace(temp,path)

class QueueBusy(RuntimeError):pass
class Lease:
    """A held OS lock, not lock-file existence; released when the owning process exits."""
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
        except OSError as error:
            self.file.close();self.file=None;raise QueueBusy('queue has a live OS lease holder') from error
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

def validate_responses(inputs,responses):
    if len(inputs)!=len(responses):raise ValueError('worker response count mismatch')
    for x,y in zip(inputs,responses):
        if (x['id'],x['instruction_lang'])!=(y.get('id'),y.get('instruction_lang')):raise ValueError('worker response identity mismatch')
        if not isinstance(y.get('response'),str) or not isinstance(y.get('raw_response'),str):raise ValueError('worker response text required')
        if y.get('generation_status') not in {'eos','budget_exhausted','error'}:raise ValueError('unknown worker status')
        if y['generation_status']!='eos' and y['response']!='':raise ValueError('incomplete output must not be scored as completed')
        if type(y.get('generated_tokens')) is not int or y['generated_tokens']<0:raise ValueError('invalid generation count')

def run_queue(model_path,input_path,out,batch_size=8,max_new_tokens=127,threads=2,max_batches=None):
    started=time.perf_counter();model_path=Path(model_path);input_path=Path(input_path);out=Path(out)
    if type(batch_size) is not int or batch_size<1 or type(threads) is not int or threads<1 or type(max_new_tokens) is not int or not 1<=max_new_tokens<=127:raise ValueError('invalid inference budget')
    if max_batches is not None and (type(max_batches) is not int or max_batches<0):raise ValueError('invalid invocation batch budget')
    input_bytes=input_path.read_bytes();inputs=[json.loads(line) for line in input_bytes.decode('utf8').splitlines() if line.strip()]
    if not inputs or len({(r['id'],r['instruction_lang']) for r in inputs})!=len(inputs):raise ValueError('empty or duplicate input list')
    for row in inputs:validate_input(row)
    signature={'version':'reservation-queue-1','model_sha256':file_digest(model_path),'input_sha256':digest_bytes(input_bytes),
               'batch_size':batch_size,'max_new_tokens':max_new_tokens,'threads':threads,'torch_version':str(torch.__version__),
               'python_version':platform.python_version(),'device':'cpu','dtype':'float32','sources':{name:file_digest(HERE/name) for name in SOURCES}}
    fingerprint=digest_bytes(canonical(signature).encode());out.mkdir(parents=True,exist_ok=True)
    with Lease(out/'queue.lock'):
        manifest_path=out/'manifest.json'
        if manifest_path.exists():
            manifest=unseal(manifest_path)
            if manifest['signature']!=signature:raise ValueError('queue source/input/model/runtime signature mismatch')
        else:
            if set(p.name for p in out.iterdir())-{'queue.lock'}:raise ValueError('new queue directory contains unrelated files')
            manifest={'signature':signature,'fingerprint':fingerprint,'rows':len(inputs),'batches':(len(inputs)+batch_size-1)//batch_size,'model_metadata':None}
            atomic_json(manifest_path,seal(manifest))
        shards=out/'shards';shards.mkdir(exist_ok=True);invocations=out/'invocations';invocations.mkdir(exist_ok=True)
        expected={f'{i:06d}.json' for i in range(manifest['batches'])}
        if {p.name for p in shards.glob('*.json')}-expected:raise ValueError('unexpected committed shard')
        completed={};new_calls=Counter();new_batches=0;new_rows=0;model=None;vocab=None
        for index in range(manifest['batches']):
            begin=index*batch_size;batch=inputs[begin:begin+batch_size];path=shards/f'{index:06d}.json'
            if path.exists():
                result=unseal(path)
                if result['fingerprint']!=fingerprint or result['index']!=index or result['begin']!=begin or result['rows']!=len(batch):raise ValueError('shard position/signature mismatch')
                validate_responses(batch,result['responses']);completed[index]=result
        for index in range(manifest['batches']):
            if index in completed:continue
            if max_batches is not None and new_batches>=max_batches:break
            if model is None:
                torch.set_num_threads(threads);torch.use_deterministic_algorithms(True)
                model,vocab,bundle=load_bundle(model_path)
                if file_digest(model_path)!=signature['model_sha256']:raise ValueError('model file changed while loading')
                metadata={'architecture':bundle['architecture'],'state_digest':bundle['state_digest'],'selected_step':bundle['selected_step'],
                          'training_signature':bundle['training_signature'],'validation_joint_rate':bundle['validation_joint_rate']}
                if manifest['model_metadata'] is not None and manifest['model_metadata']!=metadata:raise ValueError('model metadata mismatch')
                manifest['model_metadata']=metadata;atomic_json(manifest_path,seal(manifest))
            begin=index*batch_size;batch=inputs[begin:begin+batch_size];before=dict(model.calls);tick=time.perf_counter();error=None
            try:
                responses=translate(model,vocab,batch,max_new_tokens);validate_responses(batch,responses)
            except (ValueError,RuntimeError) as exc:
                error={'type':type(exc).__name__,'message':str(exc)}
                responses=[{'id':r['id'],'instruction_lang':r['instruction_lang'],'response':'','raw_response':'','generation_status':'error','generated_tokens':0,'error':error} for r in batch]
            delta={k:v-before.get(k,0) for k,v in model.calls.items() if v-before.get(k,0)}
            result={'fingerprint':fingerprint,'index':index,'begin':begin,'rows':len(batch),'responses':responses,'error':error,
                    'calls':delta,'seconds':time.perf_counter()-tick}
            atomic_json(shards/f'{index:06d}.json',seal(result));completed[index]=result;new_calls.update(delta);new_batches+=1;new_rows+=len(batch)
            atomic_json(out/'cursor.json',{'completed_indices':sorted(completed),'cached_only':True})
        responses=[];all_calls=Counter();status=Counter();pending=0
        for index in range(manifest['batches']):
            if index in completed:
                responses.extend(completed[index]['responses']);all_calls.update(completed[index]['calls'])
                status.update(r['generation_status'] for r in completed[index]['responses'])
            else:pending+=len(inputs[index*batch_size:index*batch_size+batch_size])
        # Missing pending inputs remain absent here; the scorer retains them in the input denominator.
        atomic_rows(out/'responses.jsonl',responses)
        summary={'fingerprint':fingerprint,'input_rows':len(inputs),'completed_rows':len(responses),'pending_rows':pending,
                 'complete':pending==0,'statuses':dict(status),'calls_committed':dict(all_calls),'completed_batches':len(completed)}
        atomic_json(out/'summary.json',summary);atomic_json(out/'cursor.json',{'completed_indices':sorted(completed),'cached_only':True})
        report={'new_batches':new_batches,'new_rows':new_rows,'new_calls':dict(new_calls),'model_loaded':model is not None,
                'seconds_this_invocation':time.perf_counter()-started,'summary':summary}
        names=[int(p.stem) for p in invocations.glob('*.json')];number=max(names,default=-1)+1
        atomic_json(invocations/f'{number:06d}.json',report)
        return report
