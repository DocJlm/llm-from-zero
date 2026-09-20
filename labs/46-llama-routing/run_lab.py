"""Persist original CPU arithmetic; refuse to overwrite any existing output."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import torch
import mechanisms as m
import oracles as o


def observations():
    torch.set_num_threads(1)
    x,r,a,b,c=m.example()
    y,s,g,idx,count=m.route(x,r,a,b,c)
    dense,*_,dense_count=m.route(x,r,a,b,c,mode='all_zero')
    wrong=m.route(x,r,a,b,c,mode='output_gate')[0]
    scalar=torch.tensor(o.routed(*[z.tolist() for z in (x,r,a,b,c)]),dtype=m.DTYPE)
    biased=m.route(x,r,a,b,c,mode='all_zero',bias=.1)[0]-m.route(x,r,a,b,c,bias=.1)[0]
    router=r.clone().requires_grad_()
    target=torch.tensor([[.1,.3],[-.2,.4],[.5,-.1]],dtype=m.DTYPE)
    before=(m.route(x,router,a,b,c)[0]-target).square().mean()
    before.backward();grad=router.grad.clone()
    updated=router.detach()-.2*grad
    after=(m.route(x,updated,a,b,c)[0]-target).square().mean()
    n=9
    q=torch.tensor([[.2+i*.1,(-1)**i*.3] for i in range(n)],dtype=m.DTYPE)
    k=torch.tensor([[.5-i*.03,.1+i*.07] for i in range(n)],dtype=m.DTYPE)
    v=torch.tensor([[float(i),i*i*.1] for i in range(n)],dtype=m.DTYPE)
    full=m.attend(q,k,v,list(range(n)),list(range(n)))[0]
    chunked=m.cached_attention(q,k,v,[2,3,4])
    singles=m.cached_attention(q,k,v,[1]*n)
    oracle=torch.tensor(o.attention(q.tolist(),k.tolist(),v.tolist(),list(range(n)),list(range(n))),dtype=m.DTYPE)
    zero=torch.zeros((6,1),dtype=m.DTYPE);values=torch.tensor([[0.],[0.],[0.],[3.],[3.],[3.]],dtype=m.DTYPE)
    correct=m.attend(zero[5:],zero,values,[5],list(range(6)))[0].item()
    dropped=m.attend(zero[5:],zero,values,[5],list(range(6)),kind='global')[0].item()
    return {'scope':'Original small tensors; no Llama weights, real model outputs, GPU or full training.',
            'environment':{'python':platform.python_version(),'torch':torch.__version__,'dtype':'float64','initialization':'fixed explicit tensors, no random sampling'},
            'routing':{'inputs':x.tolist(),'router':r.tolist(),'scores':s.tolist(),'gates':g.tolist(),'indices':idx.tolist(),
                       'input_gate_output':y.tolist(),'output_gate_counterexample':wrong.tolist(),
                       'oracle_max_error':(y-scalar).abs().max().item(),'all_zero_max_error':(y-dense).abs().max().item(),
                       'selected_expert_calls':count,'all_zero_expert_calls':dense_count,'bias_counterexample_delta':biased.tolist(),
                       'target':target.tolist(),'step_size':.2,'before_mse':before.item(),'router_gradient':grad.tolist(),
                       'after_router':updated.tolist(),'after_mse':after.item(),
                       'indices_after_update':m.route(x,updated,a,b,c)[3].tolist()},
            'positions':{'six_layer_kinds':[m.layer_kind(i) for i in range(6)],
                         'q4_visible':{kind:m.visibility([4],list(range(9)),kind).nonzero()[:,1].tolist() for kind in ['chunk','sliding','global']},
                         'q3_visible':{kind:m.visibility([3],list(range(9)),kind).nonzero()[:,1].tolist() for kind in ['chunk','sliding','global']},
                         'multipliers_floor4':m.query_multiplier(list(range(9))).tolist(),
                         'full_output':full.tolist(),'scalar_oracle_max_error':(full-oracle).abs().max().item(),
                         'segmented_max_error':(full-chunked).abs().max().item(),'single_step_max_error':(full-singles).abs().max().item(),
                         'position5_correct_same_chunk':correct,'position5_dropped_chunk_mask':dropped},
            'resources':{'conditions':{'batch':1,'length':12,'chunk':3,'layers':8,'nope_interval':4,'kv_heads':2,'query_heads':4,'head_dim':8,'bytes_per_element':2},**m.resource_ledger()},
            'parameter_resources':m.parameter_counterexamples()}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(f'Output already exists: {args.output}')
    result=observations();folder=Path(__file__).resolve().parent
    result['code_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [folder/'run_lab.py',folder/'mechanisms.py',folder/'oracles.py']}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps({'routing':result['routing'],'positions':result['positions'],'resources':result['resources'],
                      'parameter_resources':result['parameter_resources']},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
