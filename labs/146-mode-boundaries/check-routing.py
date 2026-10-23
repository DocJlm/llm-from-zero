import argparse
import torch
from common import require,new_dir,write_json
from model import FeedForward,DEFAULT
from reference import topk
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();torch.set_num_threads(1);torch.manual_seed(146);rows=[];calls=0
 for k in [1,2,4]:
  c=dict(DEFAULT,top_k=k);block=FeedForward(c).eval()
  for n in [1,3,7]:
   x=torch.randn(1,n,64);mask=torch.ones(1,n,dtype=torch.bool)
   if n>1:mask[0,-1]=False
   with torch.no_grad():
    actual,_,stats=block(x,mask);calls+=1;expected=torch.zeros_like(x);expert_counts=[0]*8
    for i in range(n):
     if not mask[0,i]:continue
     value=x[0,i:i+1];logits=block.router(value).squeeze(0).tolist();selected,weights=topk(logits,k);y=block.shared(value)
     for e,w in zip(selected,weights):y=y+w*block.experts[e](value);expert_counts[e]+=1
     expected[0,i]=y[0]
    error=float((actual-expected).abs().max());require(error<2e-7 and stats['expert_rows']==expert_counts and stats['routed_rows']==int(mask.sum())*k,'Independent per-row reference')
   rows.append({'top_k':k,'input_positions':n,'valid_positions':int(mask.sum()),'max_error':error,'expert_rows':expert_counts})
 out=new_dir(a.out);r={'passed':True,'cases':rows,'direct_feedforward_calls':calls,'root_model_calls':0,'backward':0,'optimizer_updates':0};write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
