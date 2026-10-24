"""Independent scalar enumeration of target validity, EOS and gradient paths."""
import argparse,math
import torch
import codec,model,reference
from model import Config,RuleDraftModel,collate,loss_terms,supervision_masks
from common import new_dir,write_json,require
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=new_dir(args.out);torch.set_num_threads(2);torch.manual_seed(150);checks=[]
 def yes(name,value,**data):require(value,name);checks.append({'name':name,**data})
 cases=[([257,259,260,261,50,262],[0]*6,[False,False,True,True,True,True]),([257,262,0],[0,0,-1],[False,True,False]),([257,259,51,262,257,259,52,262],[0]*4+[1]*4,[False,False,True,True,False,False,True,True]),([257,0,259,50,262],[0,-1,0,0,0],[False,False,False,True,True]),([257,259,50,0,0],[0,0,0,-1,-1],[False,False,True,False,False])]
 tables=[]
 for ci,(tokens,ds,sup) in enumerate(cases):
  valid=[t!=0 for t in tokens];batch={'ids':torch.tensor([tokens]),'valid':torch.tensor([valid]),'docs':torch.tensor([ds]),'supervised':torch.tensor([sup])};actual=supervision_masks(batch);want=[]
  for distance in [1,2]:
   mask=[]
   for i in range(len(tokens)-distance):
    j=i+distance;segment=range(i,j+1);ok=sup[j] and all(valid[k] for k in segment) and all(ds[k]==ds[i] for k in segment) and all(tokens[k]!=codec.EOS for k in range(i,j));mask.append(ok)
   want.append(mask)
  yes('mask-table/'+str(ci),[x[0].tolist() for x in actual]==want);tables.append({'ids':tokens,'docs':ds,'supervised':sup,'main':want[0],'mtp':want[1]})
 cfg=Config(hidden=8,q_heads=2,kv_heads=1,head_dim=6,dense=12,experts=4,expert_width=6,context=64);m=RuleDraftModel(cfg).double();sample={'mode':'direct','input_ids':codec.prompt('X','direct'),'target_ids':codec.target('','1','direct')};b=collate([sample]);r0=loss_terms(m,b,0);g0=torch.autograd.grad(r0['loss'],[m.eh.weight,m.embedding.weight,m.head.weight],allow_unused=True)
 yes('lambda-zero-keeps-aux-value-but-zero-gradient',r0['aux_counts'].item()>0 and g0[0] is not None and torch.count_nonzero(g0[0]).item()==0)
 r1=loss_terms(m,b,.1);aux=r1['aux_per_sample'].mean();g1=torch.autograd.grad(aux,[m.eh.weight,m.embedding.weight,m.head.weight,m.blocks[0].attn.q.weight]);yes('aux-connected-to-shared-and-main',all(torch.isfinite(g).all() and g.abs().max()>0 for g in g1))
 m.eval()
 with torch.no_grad():
  holes=torch.tensor([[257,0,259,50,262]]);hv=holes!=0;hd=torch.where(hv,torch.zeros_like(holes),torch.full_like(holes,-1));hr=m(holes,hv,hd);_,expected=reference.full(m,holes,hv,hd,codec.EOS);torch.testing.assert_close(hr['mtp']['logits'],expected,atol=1e-10,rtol=1e-8);yes('middle-padding-mtp-position-reference',hr['mtp']['positions'].tolist()==[[0,0,2,0]])
  nh=torch.where(hr['mtp']['valid'],holes[:,1:],torch.zeros_like(holes[:,1:]));dh=hr['mtp']['docs'];ph=hr['mtp']['positions'];before=m.draft(nh[:,:2],hr['main']['hidden'][:,:2],hr['mtp']['valid'][:,:2],dh[:,:2],ph[:,:2],request='holes',use_cache=True);after=m.draft(nh[:,2:],hr['main']['hidden'][:,2:-1],hr['mtp']['valid'][:,2:],dh[:,2:],ph[:,2:],cache=before['cache'],request='holes',use_cache=True);torch.testing.assert_close(after['logits'],expected[:,2:],atol=1e-10,rtol=1e-8);yes('middle-padding-mtp-cache',True)
  ended=m.main(torch.tensor([[257,259,codec.EOS]]),request='ended',use_cache=True)
  try:m.main(torch.tensor([[50]]),cache=ended['cache'],request='ended',use_cache=True)
  except ValueError:yes('cached-eos-stops-document',True)
  else:raise AssertionError('EOS continuation')
  fresh=m.main(torch.tensor([[257,50]]),docs=torch.ones(1,2,dtype=torch.long),cache=ended['cache'],request='ended',use_cache=True);yes('new-document-after-eos',fresh['positions'].tolist()==[[0,1]])
  try:m.draft(torch.tensor([[codec.EOS]]),torch.zeros(1,1,8,dtype=torch.float64))
  except ValueError:yes('mtp-eos-consumption-rejected',True)
  else:raise AssertionError('MTP EOS')
 for key,bad in [('theta',float('inf')),('eps',float('nan')),('route_scale',True),('head_dim',5),('top_k',9),('q_heads',3)]:
  args_={key:bad}
  try:Config(**args_).check()
  except ValueError:yes('bad-config/'+key,True)
  else:raise AssertionError(key)
 report={'passed':True,'checks':checks,'check_count':len(checks),'mask_tables':tables,'autograd_calls':2,'optimizer_updates':0,'model_call_counters':model.COUNTERS,'note':'Mask-only invalid/hole examples do not claim packed-row loss equals averaging separate samples; normal collate uses one question-mode sample per row'};write_json(out/'results.json',report);print({k:report[k] for k in ['passed','check_count','autograd_calls','model_call_counters','optimizer_updates']})
if __name__=='__main__':main()
