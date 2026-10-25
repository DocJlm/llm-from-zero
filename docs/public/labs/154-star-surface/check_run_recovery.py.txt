"""Compare actual continuous/resumed checkpoints; no model execution."""
import argparse
import json
from pathlib import Path
import torch
from star3d_run.common import load_torch
from star3d.io import load_json,write_json

def main(first,second,output):
    first,second,output=map(Path,[first,second,output])
    if output.exists():raise FileExistsError(output)
    counts={'tensor_leaves':0,'scalar_leaves':0}
    def same(a,b,path):
        if isinstance(a,torch.Tensor):
            assert isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b),path
            counts['tensor_leaves']+=1
        elif isinstance(a,dict):
            assert isinstance(b,dict) and a.keys()==b.keys(),path
            for k in a:same(a[k],b[k],path+'/'+str(k))
        elif isinstance(a,(tuple,list)):
            assert type(a)==type(b) and len(a)==len(b),path
            for i,(x,y) in enumerate(zip(a,b)):same(x,y,path+'/'+str(i))
        else:
            assert type(a)==type(b) and a==b,(path,a,b)
            counts['scalar_leaves']+=1
    same(load_torch(first/'checkpoint-000006.pt'),load_torch(second/'checkpoint-000006.pt'),'checkpoint')
    a=[json.loads(x) for x in (first/'rank-0-steps.jsonl').read_text().splitlines()]
    b=[json.loads(x) for x in (second/'rank-0-steps.jsonl').read_text().splitlines()]
    same(a[3:],b,'subsequent_steps')
    same(load_json(first/'selection.json'),load_json(second/'selection.json'),'selection')
    write_json(output,{'passed':True,**counts,'steps_compared':[4,5,6],
        'scope':'all checkpoint values, subsequent sampling/loss/lr/gradient logs and selection; not serialized container bytes',
        'first':str(first),'second':str(second),'neural_calls':0,'optimizer_updates':0})
    print(json.dumps({'passed':True,**counts}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--first',required=True);p.add_argument('--second',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();main(a.first,a.second,a.output)
