"""Public-input model generation; no reference file or exact checker access."""
import argparse
from pathlib import Path
import torch
from runtime import require,new_output,write
from public_data import load_public
from checkpointing import inference
from model import sample
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--source',required=True);p.add_argument('--split',choices=['train','dev','test','unseen'],default='test');p.add_argument('--limit',type=int,default=4);p.add_argument('--max-tokens',type=int,default=512);p.add_argument('--seed',type=int,default=144);p.add_argument('--out',required=True);a=p.parse_args();require(not Path(a.out).exists(),'Output already exists');torch.set_num_threads(1)
 problems,metadata,identity=load_public(a.data);chosen=[p for p,m in zip(problems,metadata) if m['split']==a.split];require(1<=a.limit<=len(chosen),'Invalid limit');model,dependency=inference(a.source,identity,['G','G-RL']);generator=torch.Generator().manual_seed(a.seed);records=[]
 for p in chosen[:a.limit]:
  raw=sample(model,codec.prompt('G',p),a.max_tokens,generator=generator)
  try:certificate=codec.decode_response(raw['tokens'],'G');error=None
  except (ValueError,UnicodeError) as e:certificate=None;error=str(e)
  records.append({'problem_id':p['id'],'raw':raw,'certificate':certificate,'parse_error':error})
 out=new_output(a.out);write(out/'results.json',{'mode':'neural','dependency':dependency,'data_identity':identity,'split':a.split,'records':records,'exact_checker_used':False,'reference_files_read':False,'scope':'Unfiltered actual model output; invalid output is retained'})
 print({'problems':len(records),'generated_tokens':sum(r['raw']['output_tokens'] for r in records),'parsed':sum(r['certificate'] is not None for r in records)})
if __name__=='__main__':main()
