from pathlib import Path
import argparse,json,time
from spec import canonical
from runtime_data import Data
import checkpoint as ck
import training
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--resume',type=Path);ap.add_argument('--stop-after',type=int)
    for k,v in training.DEFAULTS.items():
        if k!='schedule':ap.add_argument('--'+k.replace('_','-'),type=type(v),default=v)
    a=ap.parse_args();s={k:getattr(a,k) if k!='schedule' else v for k,v in training.DEFAULTS.items()};training.validate_settings(s);a.out.mkdir(parents=True,exist_ok=False);ck.setup(s['seed'],s['threads']);data=Data(a.data,a.views)
    resume=ck.load(a.resume,'training151-v1') if a.resume else None;start=time.perf_counter();state=training.train(data,s,a.stop_after,resume);elapsed=time.perf_counter()-start
    training.validate_state(state,data.identity,s);checksum=ck.save(a.out/'checkpoint.pt',state)
    (a.out/'state-tree.json').write_bytes(canonical(ck.tree(state))+b'\n');(a.out/'training-log.json').write_bytes(canonical(state['training_log'])+b'\n');(a.out/'validation-history.json').write_bytes(canonical(state['validation_history'])+b'\n');(a.out/'read-audit.json').write_bytes(canonical(data.audit.events)+b'\n')
    report={'kind':'training151-v1','settings':s,'step':state['step'],'payload_sha256':checksum,'model_sha256':state['model_sha256'],'best_metrics':None if state['best'] is None else state['best']['metrics'],'logical_counters':state['counters'],'physical_update_range':[0 if resume is None else resume['step'],state['step']],'seconds':elapsed,'read_events':len(data.audit.events),'optimizer_coverage':len(state['optimizer']['state']),'inactive_parameters':training.inactive(s['arm']),'full_learning_completed':state['step']==3000 and s['updates']==3000}
    (a.out/'summary.json').write_bytes(canonical(report)+b'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
