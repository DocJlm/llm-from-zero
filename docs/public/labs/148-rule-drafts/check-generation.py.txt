"""Actual bounded stochastic checkpoint/order checks, plus full greedy equality."""
import argparse,copy
from pathlib import Path
import torch
import checkpoint,generation,model
from common import new_dir,read_json,write_json,require,file_sha
from dataset import public_rows,requests

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--random-full',required=True);p.add_argument('--random-first-resumed',required=True);p.add_argument('--random-paused',required=True);p.add_argument('--random-resumed',required=True);p.add_argument('--random-ready',required=True);p.add_argument('--random-ready-resumed',required=True);p.add_argument('--base',required=True);p.add_argument('--single',required=True);p.add_argument('--double',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(2);trained=checkpoint.load(a.checkpoint,'training148-v1');m=checkpoint.validate_training(trained).eval();checks=[]
 def load(path):return checkpoint.load(Path(path)/'generation.pt','generation148-v1')
 full=load(a.random_full);paused=load(a.random_paused);resumed=load(a.random_resumed);first=load(a.random_first_resumed)
 require(full['payload_sha256']==resumed['payload_sha256']==first['payload_sha256'],'Random payload recovery');require((Path(a.random_full)/'samples.json').read_bytes()==(Path(a.random_resumed)/'samples.json').read_bytes()==(Path(a.random_first_resumed)/'samples.json').read_bytes(),'Random samples bytes');require(paused['index']>=1 and paused['states'][paused['index']]['phase']=='verify','Completed plus pending boundary')
 ready=load(a.random_ready);ready_resumed=load(a.random_ready_resumed);require(ready['generated_tokens']>0 and ready['states'][ready['index']]['phase']=='ready' and ready_resumed['payload_sha256']==full['payload_sha256'],'Committed-boundary recovery');require((Path(a.random_full)/'samples.json').read_bytes()==(Path(a.random_ready_resumed)/'samples.json').read_bytes(),'Committed-boundary sample bytes');checks.append({'name':'committed_boundary_recovery','committed_tokens_at_pause':ready['generated_tokens'],'payload_exact':True,'samples_same_bytes':True})
 checks.append({'name':'random_recovery','payload_sha256':full['payload_sha256'],'samples_sha256':file_sha(Path(a.random_full)/'samples.json'),'completed_before_pause':paused['index'],'pending_before_pause':sum(r['phase']=='verify' for r in paused['states']),'committed_tokens_at_pause':paused['generated_tokens'],'final_tokens':full['generated_tokens']})
 with torch.no_grad():
  for state in [paused,ready,full]:
   public,data_id=public_rows(a.data,state['settings']['split']);rows=requests(public,state['settings']['limit'],state['settings']['modes']);generation.validate_state(state,rows,m,state['settings'],trained['payload_sha256'],data_id)
  reverse=generation.initialize(m,list(reversed(rows)),full['settings'],trained['payload_sha256'],data_id,{})
  while reverse['index']<len(rows):generation.advance(m,reverse,{})
  require({r['id']:checkpoint.payload_digest(r) for r in full['states']}=={r['id']:checkpoint.payload_digest(r) for r in reverse['states']},'Request ordering changed per-request trajectory')
  checks.append({'name':'request_order_independence','requests':len(rows),'complete_per_request_state_exact':True})
  baseline=read_json(Path(a.base)/'samples.json')
  for name in ['base','single','double']:
   path=Path(getattr(a,name));state=load(path);s=state['settings'];public,data_id=public_rows(a.data,s['split']);rows=requests(public,s['limit'],s['modes']);generation.validate_state(state,rows,m,s,trained['payload_sha256'],data_id)
   samples=read_json(path/'samples.json');require([(r['id'],r['output_ids'],r['complete'],r['stop_reason']) for r in samples]==[(r['id'],r['output_ids'],r['complete'],r['stop_reason']) for r in baseline],'Greedy output equality');require(s['max_new']==256 and s['limit']==6 and s['modes']=='all' and state['index']==18,'Full diagnostic budget');checks.append({'name':'greedy_'+name,'requests':len(samples),'max_new':s['max_new'],'tokens':state['generated_tokens'],'stats':{k:sum(r['stats'][k] for r in samples) for k in generation.STAT_KEYS},'same_output_tokens':True})
 report={'passed':True,'checks':checks,'model_counters':model.COUNTERS,'optimizer_updates':0,'scope':'Actual small-model recovery and same-checkpoint greedy equality; stochastic distribution proof is separate; no quality or speedup claim'};write_json(out/'results.json',report);print({'passed':True,'checks':len(checks),'model_counters':model.COUNTERS})
if __name__=='__main__':main()
