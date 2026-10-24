"""Transparent target/draft fixtures exercise acceptance/EOS branches, not neurons."""
import argparse
from types import SimpleNamespace
import torch
from common import new_dir,write_json
import codec,generation
from model import Config
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);checks=[];all_counts=[]
class Pixels:
    def pixels(self,row):return torch.zeros(1,48,160)
class Target:
    config=Config()
    def __init__(self,sequence):self.sequence=sequence
    def __call__(self,ids,pixels=None,image_features=None,cache=None):
        past=0 if cache is None else cache['valid'].shape[1];n=ids.shape[1];length=past+n;pl=len(codec.prompt('READ'));logits=torch.full((1,n,136),-80.)
        for j in range(n):index=max(0,past+j-(pl-1));token=self.sequence[min(index,len(self.sequence)-1)];logits[0,j,token]=80.
        return {'logits':logits,'cache':{'valid':torch.ones(1,length,dtype=torch.bool),'layers':[(torch.zeros(1,2,length,16),torch.zeros(1,2,length,16)) for _ in range(4)]},'states':[torch.zeros(1,n,64) for _ in range(4)],'image_features':torch.zeros(1,128,64) if image_features is None else image_features}
class Draft:
    def __init__(self,sequence):self.sequence=sequence
    def __call__(self,*args):
        logits=torch.full((1,1,4,136),-80.)
        for i,t in enumerate(self.sequence,1):logits[0,0,i,t]=80.
        return logits
def check(name,ok):assert ok,name;checks.append(name)
row={'request_id':'a'*64,'mode':'READ'};s={'algorithm':'draft','sampling':'greedy','temperature':1.,'seed':150,'max_tokens':8};A,B,C,D,E=[ord(x)+8 for x in 'ABCDE']
target=Target([A,B,codec.EOS]);draft=Draft([codec.EOS]*3);c=generation.counters();state=generation.start(target,Pixels(),row,s,c);generation.step(target,draft,state,s,c)
check('unverified_draft_EOS_does_not_stop',state['tokens']==[A] and state['pending']==B and not state['finished'])
generation.step(target,draft,state,s,c);check('confirmed_first_EOS_stops_and_crops',state['tokens']==[A,B,codec.EOS] and state['finished'] and state['cache']['valid'].shape[1]==len(state['prompt'])+3);all_counts.append(c)
target=Target([A,B,C,D,E]);draft=Draft([B,C,D]);c=generation.counters();state=generation.start(target,Pixels(),row,s,c);generation.step(target,draft,state,s,c)
check('all_candidates_accepted_bonus_pending_not_committed',state['tokens']==[A,B,C,D] and state['pending']==E and state['cache']['valid'].shape[1]==len(state['prompt'])+4);all_counts.append(c)
c=generation.counters();state=generation.start(target,Pixels(),row,s,c);generation.step(target,draft,state,s,c,commit_limit=1)
check('pause_inside_verified_block_crops_to_boundary',state['tokens']==[A] and state['pending']==B and len(state['stream']['uniforms'])==2 and state['cache']['valid'].shape[1]==len(state['prompt'])+1 and c['discarded_verified_tokens']==3);all_counts.append(c)
s=dict(s,max_tokens=1);c=generation.counters();state=generation.start(target,Pixels(),row,s,c);generation.step(target,draft,state,s,c)
check('budget_terminal_has_no_pending',state['tokens']==[A] and state['finished'] and state['end_reason']=='budget' and state['pending'] is None and len(state['stream']['uniforms'])==1);all_counts.append(c)
result={'passed':True,'checks':checks,'checks_count':len(checks),'transparent_fixture_counts':{k:sum(c[k] for c in all_counts) for k in generation.counters()},'neural_calls':0,'optimizer_updates':0,'scope':'Source generation driver with explicit fabricated logits/zero KV, separate from real model runs'}
write_json(out/'result.json',result);print({'passed':True,'checks':len(checks),'actual_neural_calls':0})
