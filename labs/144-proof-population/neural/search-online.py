import argparse
from pathlib import Path
from runtime import require,read,write,new_output
from public_data import load_public
from online_engine import run,validate_checkpoint
from online_common import save_checkpoint
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--config',required=True);p.add_argument('--split',choices=['train','dev','test','unseen'],default='test');p.add_argument('--limit',type=int,default=2);p.add_argument('--g');p.add_argument('--v');p.add_argument('--f');p.add_argument('--patch');p.add_argument('--rank');p.add_argument('--resume');p.add_argument('--replay');p.add_argument('--stop-after-round',type=int);p.add_argument('--out',required=True);a=p.parse_args();require(not Path(a.out).exists(),'Output exists');require(not(a.resume and a.replay),'Resume/replay are exclusive')
 problems,metadata,identity=load_public(a.data);chosen=[p for p,m in zip(problems,metadata) if m['split']==a.split];require(1<=a.limit<=len(chosen),'Invalid problem limit');chosen=chosen[:a.limit];config=read(a.config)
 if a.replay:
  saved=read(a.replay);state=validate_checkpoint(saved,chosen,identity,config);out=new_output(a.out);write(out/'checkpoint.json',saved);write(out/'replay.json',{'passed':True,'phase':state['phase'],'requests':len(state['requests']),'model_calls_executed':0,'scope':'Transcript structural replay; not regenerating model output or authenticating its origin'});return
 from online_roles import NeuralRoles
 paths={'G':a.g,'V':a.v,'F':a.f,'PATCH':a.patch,'RANK':a.rank};require(all(paths.values()),'Provide G/V/F/PATCH/RANK checkpoints');provider=NeuralRoles(paths,identity);checkpoint=run(chosen,identity,config,provider,read(a.resume) if a.resume else None,a.stop_after_round);out=new_output(a.out);save_checkpoint(out/'checkpoint.json',checkpoint['payload']);s=checkpoint['payload'];summary={'mode':'neural','phase':s['phase'],'problems':len(s['tasks']),'candidates':sum(len(t['archive']) for t in s['tasks']),'requests':len(s['requests']),'input_tokens':s['input_tokens'],'output_tokens':s['output_tokens'],'spent_tokens':s['spent_tokens'],'transformer_input_tokens':s['transformer_input_tokens'],'budget_overshoot':max(0,s['spent_tokens']-config['token_budget']),'selected':[t['selected'] for t in s['tasks']],'unit':'frozen tokenizer input plus sampled/scored output tokens; not JSON lexical units or a bill'};write(out/'results.json',summary);print(summary)
if __name__=='__main__':main()
