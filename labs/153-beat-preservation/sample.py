from pathlib import Path
import argparse,json,time
from protocol import parse_json,write_json
from read_audit import Gate
from runtime_data import Inputs,contract
import checkpoint as ck
import training,generation

def execute(view,key,model_file,out,arm,seed=153,threads=2,ids=None,resume=None,previous=None,stop_evals=None,stop_requests=None):
    view=Path(view).resolve();out=Path(out).resolve();model_file=Path(model_file).resolve();resume=Path(resume).resolve() if resume else None;previous=Path(previous).resolve() if previous else (resume.parent if resume else None)
    ck.require(not out.exists(),'new sampling output directory');ck.setup(seed,threads)
    s=generation.config(arm,seed,key,contract()['views'][key]['request_ids'] if ids is None else ids,threads)
    allowed=ck.sources(generation.KIND)+ck.sources(training.KIND)+[model_file]+([resume] if resume else [])
    roots=[ck.ROOT.parent,view,model_file.parent]+([resume.parent] if resume else [])+([previous] if previous else [])
    gate=Gate(roots,allowed,outputs=[out]);started=time.perf_counter()
    with gate.active():
        inputs=Inputs(view,key,gate);train_state=ck.load(model_file,training.KIND);model=generation.restored_model(train_state,arm);saved=ck.load(resume,generation.KIND) if resume else None
        gate.phase='sampling'
        state,physical=generation.run(model,inputs,train_state,s,out,saved,previous,gate,stop_evals,stop_requests)
        payload=ck.save(out/'state.pt',state);write_json(out/'state-tree.json',ck.tree(state));write_json(out/'requested-ids.json',s['ids']);write_json(out/'loader-reads.json',inputs.view.store.audit)
        summary={'kind':generation.KIND,'config':s,'phase':state['phase'],'completed_requests':len(state['completed']),'requested':len(s['ids']),'logical_evaluations':state['evaluations'],'logical_encoded_requests':state['encoded_requests'],'physical_counts':physical,'payload_sha256':payload,'model_sha256':state['model_sha256'],'training_updates':train_state['step'],'input_identity':inputs.identity,'source_sha256':state['source_sha256'],'seconds':time.perf_counter()-started,'quality_evaluated':False}
        write_json(out/'summary.json',summary)
    write_json(out/'actual-opens.json',gate.events);return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--view',required=True);p.add_argument('--key',choices=['smokeG','smokeE','testG','testE'],required=True);p.add_argument('--model',required=True);p.add_argument('--output',required=True);p.add_argument('--arm',choices=['timed','pooled'],required=True);p.add_argument('--seed',type=int,default=153);p.add_argument('--threads',type=int,default=2);p.add_argument('--ids');p.add_argument('--resume');p.add_argument('--previous-output');p.add_argument('--stop-after-evals',type=int);p.add_argument('--stop-after-requests',type=int);a=p.parse_args()
    ids=parse_json(Path(a.ids).read_bytes()) if a.ids else None
    print(json.dumps(execute(a.view,a.key,a.model,a.output,a.arm,a.seed,a.threads,ids,a.resume,a.previous_output,a.stop_after_evals,a.stop_after_requests)))
