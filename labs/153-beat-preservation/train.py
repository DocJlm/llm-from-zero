from pathlib import Path
import argparse,json,time
from protocol import new_dir,write_json
from read_audit import Gate
from runtime_data import TrainData,CONTRACT
import checkpoint as ck
import training

def execute(views,out,arm,seed=153,threads=2,stop_after=2000,resume=None):
    views=Path(views).resolve();out=Path(out).resolve();resume=Path(resume).resolve() if resume else None
    ck.require(not out.exists(),'new output directory required');s=training.settings(arm,seed,threads);ck.setup(seed,threads)
    allowed=ck.sources(training.KIND)+([resume] if resume else [])
    gate=Gate([ck.ROOT.parent,views]+([resume.parent] if resume else []),allowed,outputs=[out]);started=time.perf_counter()
    with gate.active():
        data=TrainData(views,'train',gate);dev=TrainData(views,'dev',gate);saved=ck.load(resume,training.KIND) if resume else None
        if saved is not None:
            training.validate_state(saved,data.identity,dev.identity,s,data.worlds,{'G':data.G.ids,'E':data.E.ids},dev.validation_ids())
            ck.require(type(stop_after) is int and saved['step']<=stop_after<=2000,'stop cursor before creating output')
        else:ck.require(type(stop_after) is int and 0<=stop_after<=2000,'stop cursor')
        new_dir(out);gate.phase='training'
        state,physical=training.run(data,dev,s,stop_after,saved)
        payload=ck.save(out/'state.pt',state);write_json(out/'state-tree.json',ck.tree(state));write_json(out/'history.json',state['history']);write_json(out/'validation.json',state['validation'])
        summary={'kind':training.KIND,'settings':s,'step':state['step'],'logical_counts':state['counts'],'physical_counts':physical,'payload_sha256':payload,'model_sha256':state['model_sha256'],'source_sha256':state['source_sha256'],'seconds':time.perf_counter()-started,'full_learning_completed':state['step']==2000,'stop_limit_changes_training_plan':False}
        write_json(out/'summary.json',summary);write_json(out/'loader-reads.json',{'train_G':data.G.view.store.audit,'train_E':data.E.view.store.audit,'dev_G':dev.G.view.store.audit,'dev_E':dev.E.view.store.audit})
    write_json(out/'actual-opens.json',gate.events)
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--views',required=True);p.add_argument('--output',required=True);p.add_argument('--arm',choices=['timed','pooled'],required=True);p.add_argument('--seed',type=int,default=153);p.add_argument('--threads',type=int,default=2);p.add_argument('--stop-after',type=int,default=2000);p.add_argument('--resume');a=p.parse_args();r=execute(a.views,a.output,a.arm,a.seed,a.threads,a.stop_after,a.resume);print(json.dumps(r))
