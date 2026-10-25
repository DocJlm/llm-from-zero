import argparse,json
from pathlib import Path
import numpy as np
import torch
from doorway_world.learning import load_torch
from doorway_world.io import write_json,read_json
def equal(a,b,path='root',counts=None):
    if isinstance(a,torch.Tensor):
        assert isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b),path
        counts['tensor_leaves']+=1
    elif isinstance(a,dict):
        assert a.keys()==b.keys(),path
        for k in a:equal(a[k],b[k],path+'.'+str(k),counts)
    elif isinstance(a,(list,tuple)):
        assert type(a)==type(b) and len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)):equal(x,y,path+f'[{i}]',counts)
    else:assert type(a)==type(b) and a==b,path
def main(root,out):
    root=Path(root);rows=[]
    for kind in ['M','S','V']:
        a=load_torch(root/f'train-{kind}-v1/local-checkpoints/step-000012.pt')
        b=load_torch(root/f'resume-{kind}-v1/local-checkpoints/step-000012.pt')
        counts={'tensor_leaves':0};equal(a,b,counts=counts)
        half=load_torch(root/f'half-{kind}-v1/local-checkpoints/step-000005.pt')
        assert half['step']==5 and a['history'][:5]==half['history'] and a['history'][5:]==b['history'][5:]
        assert a['counts']['optimizer_updates']==12 and a['scheduler']['next_lr'] is None
        # All actual paired schedules retain global denominator and balanced modes.
        for step in a['history']:
            modes=[x['mode'] for x in step['schedule']]
            assert sorted(modes)==([1,1] if kind=='S' else [1,2])
            assert len({x['group'] for x in step['schedule']})==2
        rows.append({'model':kind,**counts,'entire_state_identical':True,'post_resume_updates':7,
                     'selected_step':a['best']['step'],'final_validation':a['history'][-1]['validation']})
    result={'passed':True,'comparisons':rows,'new_neural_forwards':0,'new_optimizer_updates':0,
            'total_actual_training_updates_across_runs':72,'longest_training_updates':12,'full_budget_completed':False}
    write_json(out,result);print(json.dumps(result))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--results',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.results,a.out)
