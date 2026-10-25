from pathlib import Path
import copy,json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import write_json,write_jsonl
from prefix_queue import load_checkpoint,requests,signature,validate_state,relocate,Lease
model=L/'neural-runs/core-v1/continuous/inference.pt';request_path=D/'queue-requests.jsonl';rows=requests(request_path);locked=signature(model,request_path)
base=json.loads((D/'split-state-at7.json').read_text(encoding='utf8'));mutations=[
 ('model_signature',lambda s:s['signature'].update(model_file_sha256='changed')),
 ('request_signature',lambda s:s['signature'].update(requests_file_sha256='changed')),
 ('runtime_signature',lambda s:s['signature']['runtime'].update(threads=2)),
 ('source_signature',lambda s:s['signature']['sources'].update({'prefix_queue.py':'changed'})),
 ('cursor',lambda s:s.update(cursor=7)),
 ('transactions',lambda s:s.update(transactions=8)),
 ('request_identity',lambda s:s['current'].update(request_id='other')),
 ('event_sequence',lambda s:s['current']['events'][0].update(seq=4)),
 ('missing_probability',lambda s:s['current']['events'][0].pop('logprob')),
 ('positive_probability',lambda s:s['current']['events'][0].update(logprob=.1)),
 ('forged_control',lambda s:s['current']['events'][0].update(kind='forced')),
 ('ended_pending',lambda s:s['current']['events'][-1].update(token_id=2)),
 ('logical_count',lambda s:s['logical_cost'].update(generated_tokens=6)),
 ('runtime_counter',lambda s:s['runtime_cost'].update(forward_calls=-1)),
 ('recompute_counter',lambda s:s['runtime_cost'].update(prefix_recompute_positions=999)),
 ('output_chain',lambda s:s.update(output_chain='wrong'))]
rejects=[]
with tempfile.TemporaryDirectory(prefix='counter-queue-reject-') as temp:
    empty=Path(temp)/'empty';empty.mkdir()
    validate_state(base,rows,locked,empty)
    for name,change in mutations:
        value=copy.deepcopy(base);change(value)
        try:validate_state(value,rows,locked,empty)
        except (ValueError,TypeError,KeyError) as exc:rejects.append({'name':name,'reason':str(exc)})
        else:raise AssertionError('invalid state accepted: '+name)
    bad=copy.deepcopy(rows);bad[0]['task']['initial'][0]=(bad[0]['task']['initial'][0]+1)%10;p=Path(temp)/'changed.jsonl';write_jsonl(p,bad)
    try:relocate(L/'queues/run-v1/continuous',request_path,p,model,Path(temp)/'destination')
    except ValueError as exc:assert 'ID-only' in str(exc);rejects.append({'name':'content_changing_relocation','reason':str(exc)})
    else:raise AssertionError('content mutation migration accepted')
    assert not (Path(temp)/'destination').exists()
busy=L/'queues/run-v1/continuous'
with Lease(busy/'queue.lock'):
    command=[sys.executable,'-B','-X','utf8',str(L/'prefix_queue_cli.py'),'run','--model',str(model),'--requests',str(request_path),'--out',str(busy)]
    result=subprocess.run(command,cwd=R,capture_output=True)
    (D/'busy-worker.log').write_bytes(result.stdout+result.stderr)
    assert result.returncode!=0 and b'queue busy' in result.stderr
rejects.append({'name':'second_process_lease','reason':'OS lock rejected second writer','exit_code':result.returncode})
write_json(D/'rejection-check.json',{'passed':True,'rejections':rejects,'model_calls':0,'new_generated_tokens':0})
print({'rejections':len(rejects),'model_calls':0})
