"""Odd layer-count owner mapping, beyond the default even configuration."""
import argparse
import torch
from model import Model,DEFAULT,cache_metrics
from common import new_dir,write_json,require
from estimate import parameters

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();torch.set_num_threads(1);torch.manual_seed(145);c={**DEFAULT,'layers':3,'width':32,'ffn':64};m=Model(c).eval();tokens=torch.tensor([[1,2,10,20,30]])
 with torch.no_grad():
  full=m(tokens);dup=m(tokens,use_cache=True,storage='duplicate');first=m(tokens[:,:3],use_cache=True);last=m(tokens[:,3:],cache=first['cache'],use_cache=True)
 require(set(last['cache']['kv'])=={'0','2'} and set(dup['cache']['kv'])=={'0','1','2'},'Odd owners');require(sum(p.numel() for p in m.parameters())==parameters(c),'Odd parameter formula');err=float((full['logits'][:,3:]-last['logits']).abs().max());require(err<2e-6,'Odd incremental');require(torch.equal(full['logits'],dup['logits']),'Odd duplicate')
 shared=cache_metrics(last['cache']);duplicate=cache_metrics(dup['cache']);require(shared['unique_storage_bytes']*3==duplicate['unique_storage_bytes']*2,'Odd storage ratio');out=new_dir(a.out);r={'passed':True,'config':c,'parameters':sum(p.numel() for p in m.parameters()),'max_full_incremental_error':err,'shared':shared,'duplicate':duplicate,'root_model_forward_calls':4,'backward_calls':0,'optimizer_updates':0};write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
