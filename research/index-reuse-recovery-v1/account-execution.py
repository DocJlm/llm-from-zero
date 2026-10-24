from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
portable=read(D/'portable-complete-v1.json');outside=Path(portable['outside_root'])/'149-index-reuse/workflow-verified';dest=D/'portable-evidence';dest.mkdir(exist_ok=False)
copied=[]
for p in sorted(outside.rglob('*')):
 if not p.is_file() or '.pt' in p.name:continue
 assert p.suffix in {'.json','.jsonl','.log'}
 q=dest/p.relative_to(outside);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q);assert p.read_bytes()==q.read_bytes();copied.append({'outside':str(p),'saved':rec(q)})
put(D/'portable-evidence-index.json',copied)
oldpaths={row['path'] for row in read(R/'research/index-reuse-core-v1/lab-file-index.json')}
paths=[p for p in sorted(L.rglob('execution.json')) if p.relative_to(R).as_posix() not in oldpaths]+list(sorted(dest.rglob('execution.json')))
runs=[];totals={};updates=backward=sampled=prefills=0
for p in paths:
 obj=read(p);counter=obj.get('model_counters',{});runs.append({'evidence':rec(p),**obj})
 for k,v in counter.items():totals[k]=totals.get(k,0)+v
 updates+=obj.get('optimizer_updates',0);backward+=obj.get('backward_calls',0);sampled+=obj.get('tokens_sampled',0);prefills+=obj.get('prefills',0)
 assert obj.get('GPU_calls',0)==0
assert updates==18 and backward==18 and totals['forward_attempts']==totals['forward_completed']
local=[rec(p) for p in sorted(L.rglob('*.pt'))];assert len(local)==19
put(D/'local-tensor-index.json',{'files':local,'count':19,'ignored_not_staged_or_packaged':True,'outside_tensor_count':len(portable['tensor_files_local_only']),'outside_tensors':portable['tensor_files_local_only']})
result={'passed':True,'runs':runs,'aggregate_model_counters':totals,'optimizer_updates':updates,'backward_calls':backward,'tokens_sampled':sampled,'prefills':prefills,'longest_training_trajectory_steps':6,'GPU_calls':0,'core_historical_runs_counted':False,'portable_parent_aggregate_double_counted':False,'all_new_execution_records':len(paths),'scope':'Actual saved counters across local and package verification; 18 dispersed updates, not a continuous18-step run. Internal indexer/teacher/slot counts are not extra root model calls.'}
put(D/'execution-accounting.json',result)
print({k:v for k,v in result.items() if k!='runs'});print({'portable_evidence_files':len(copied)})
