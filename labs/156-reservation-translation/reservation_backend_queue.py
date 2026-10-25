"""New queue namespace for base/F and packed models; legacy queues stay unchanged."""
from collections import Counter
from pathlib import Path
import json,platform,time
import numpy as np
import torch
from reservation_io import validate_input
from reservation_candidates import align_candidates
from reservation_backend import BACKENDS,load_backend,infer_backend
from reservation_queue import Lease,canonical,digest_bytes,file_digest,seal,unseal,atomic_json,atomic_rows,validate_responses

HERE=Path(__file__).resolve().parent
SOURCES=['reservation_backend_queue.py','backend_queue_cli.py','reservation_backend.py','reservation_quant_read.py','reservation_queue.py',
         'reservation_model.py','reservation_io.py','reservation_infer.py','reservation_fusion.py','reservation_fusion_io.py','reservation_candidates.py','protocol_contract.py']
def run_backend_queue(backend,model_path,input_path,out,candidate_path=None,batch_size=4,max_new_tokens=127,threads=2,max_batches=None):
    started=time.perf_counter();model_path=Path(model_path);input_path=Path(input_path);out=Path(out)
    if backend not in BACKENDS or type(batch_size) is not int or batch_size<1 or type(threads) is not int or threads<1 or type(max_new_tokens) is not int or not 1<=max_new_tokens<=127:raise ValueError('invalid backend queue configuration')
    if max_batches is not None and (type(max_batches) is not int or max_batches<0):raise ValueError('invalid invocation budget')
    if backend.endswith('fusion')!=(candidate_path is not None):raise ValueError('candidate path required only for fusion backends')
    raw=input_path.read_bytes();inputs=[json.loads(line) for line in raw.decode('utf8').splitlines() if line.strip()]
    if not inputs or len({(r['id'],r['instruction_lang']) for r in inputs})!=len(inputs):raise ValueError('empty or duplicate inputs')
    for row in inputs:validate_input(row)
    candidates=None;candidate_sha=None
    if candidate_path:
        candidate_bytes=Path(candidate_path).read_bytes();candidate_sha=digest_bytes(candidate_bytes)
        candidates=align_candidates(inputs,[json.loads(line) for line in candidate_bytes.decode('utf8').splitlines() if line.strip()])
    signature={'version':'reservation-backend-queue-1','backend':backend,'model_sha256':file_digest(model_path),'input_sha256':digest_bytes(raw),'candidate_sha256':candidate_sha,
               'batch_size':batch_size,'max_new_tokens':max_new_tokens,'threads':threads,'torch_version':str(torch.__version__),'numpy_version':np.__version__,
               'python_version':platform.python_version(),'device':'cpu','execution_dtype':'float32','sources':{p:file_digest(HERE/p) for p in SOURCES}}
    fingerprint=digest_bytes(canonical(signature).encode());out.mkdir(parents=True,exist_ok=True)
    with Lease(out/'queue.lock'):
        path=out/'manifest.json'
        if path.exists():
            manifest=unseal(path)
            if manifest['signature']!=signature:raise ValueError('backend queue signature mismatch')
        else:
            if set(p.name for p in out.iterdir())-{'queue.lock'}:raise ValueError('new backend queue directory is not empty')
            manifest={'signature':signature,'fingerprint':fingerprint,'rows':len(inputs),'batches':(len(inputs)+batch_size-1)//batch_size,'model_metadata':None}
            atomic_json(path,seal(manifest))
        shards=out/'shards';shards.mkdir(exist_ok=True);invocations=out/'invocations';invocations.mkdir(exist_ok=True)
        expected={f'{i:06d}.json' for i in range(manifest['batches'])}
        if {p.name for p in shards.glob('*.json')}-expected:raise ValueError('unexpected backend shard')
        completed={}
        for index in range(manifest['batches']):
            begin=index*batch_size;batch=inputs[begin:begin+batch_size];file=shards/f'{index:06d}.json'
            if file.exists():
                result=unseal(file)
                if result['fingerprint']!=fingerprint or result['index']!=index or result['begin']!=begin or result['rows']!=len(batch):raise ValueError('backend shard contract mismatch')
                validate_responses(batch,result['responses']);completed[index]=result
        model=None;vocab=None;new_calls=Counter();new_batches=0;new_rows=0
        for index in range(manifest['batches']):
            if index in completed:continue
            if max_batches is not None and new_batches>=max_batches:break
            if model is None:
                torch.set_num_threads(threads);torch.use_deterministic_algorithms(True)
                model,vocab,bundle,storage=load_backend(model_path,backend)
                if file_digest(model_path)!=signature['model_sha256']:raise ValueError('backend model changed while loading')
                metadata={'architecture':bundle['architecture'],'state_digest':bundle['state_digest'],'selected_step':bundle['selected_step'],
                          'training_signature':bundle['training_signature'],'source_validation_joint_rate':bundle['validation_joint_rate'],
                          'quantization':bundle.get('quantization'),'storage':storage}
                if manifest['model_metadata'] is not None and manifest['model_metadata']!=metadata:raise ValueError('backend metadata mismatch')
                manifest['model_metadata']=metadata;atomic_json(path,seal(manifest))
            begin=index*batch_size;batch=inputs[begin:begin+batch_size];candidate_batch=candidates[begin:begin+batch_size] if candidates is not None else None
            before=dict(model.calls);tick=time.perf_counter();error=None
            try:
                responses=infer_backend(model,vocab,batch,candidate_batch,backend,max_new_tokens);validate_responses(batch,responses)
            except (ValueError,RuntimeError) as exc:
                error={'type':type(exc).__name__,'message':str(exc)}
                responses=[{'id':r['id'],'instruction_lang':r['instruction_lang'],'response':'','raw_response':'','generation_status':'error','generated_tokens':0,'error':error} for r in batch]
            delta={key:value-before.get(key,0) for key,value in model.calls.items() if value-before.get(key,0)}
            result={'fingerprint':fingerprint,'index':index,'begin':begin,'rows':len(batch),'responses':responses,'error':error,'calls':delta,'seconds':time.perf_counter()-tick}
            atomic_json(shards/f'{index:06d}.json',seal(result));completed[index]=result;new_calls.update(delta);new_batches+=1;new_rows+=len(batch)
            atomic_json(out/'cursor.json',{'completed_indices':sorted(completed),'cached_only':True})
        responses=[];calls=Counter();statuses=Counter();pending=0
        for index in range(manifest['batches']):
            if index in completed:
                responses.extend(completed[index]['responses']);calls.update(completed[index]['calls']);statuses.update(r['generation_status'] for r in completed[index]['responses'])
            else:pending+=len(inputs[index*batch_size:index*batch_size+batch_size])
        atomic_rows(out/'responses.jsonl',responses)
        summary={'fingerprint':fingerprint,'backend':backend,'input_rows':len(inputs),'completed_rows':len(responses),'pending_rows':pending,'complete':pending==0,
                 'statuses':dict(statuses),'calls_committed':dict(calls),'completed_batches':len(completed),'execution_dtype':'float32'}
        atomic_json(out/'summary.json',summary);atomic_json(out/'cursor.json',{'completed_indices':sorted(completed),'cached_only':True})
        report={'new_batches':new_batches,'new_rows':new_rows,'new_calls':dict(new_calls),'model_loaded':model is not None,'seconds_this_invocation':time.perf_counter()-started,'summary':summary}
        numbers=[int(p.stem) for p in invocations.glob('*.json')];atomic_json(invocations/f'{max(numbers,default=-1)+1:06d}.json',report);return report
