"""Original arithmetic for two Llama drafts; no model weights or upstream execution."""
from pathlib import Path
from fractions import Fraction
import argparse
import hashlib
import io
import contextlib
import json
import math
import re
import torch

ROOT=Path(__file__).resolve().parents[1]

def build():
    torch.set_num_threads(1)
    result={"scope":"Conditional arithmetic, soft-label gradient and two original standard-library article snippets; no real Llama execution."}
    small_train,large_train=120,80
    crossing=Fraction(small_train-large_train,3-1)
    result['cost_example']={"units":"artificial; serving work in million generated tokens", "crossing":str(crossing),"at_30":{"small":150,"large":170}}
    result['kv_gib']={}
    for label,layers in [('3.1-8B',32),('3.1-70B',80)]:
        result['kv_gib'][label]={str(t):2*layers*t*8*128*2/2**30 for t in [8192,131072]}
    result['soft_label_gradients']=[]
    teacher=torch.tensor([.7,.2,.1],dtype=torch.float64)
    for probs in [[.4,.4,.2],[.7,.1,.2]]:
        logits=torch.tensor(probs,dtype=torch.float64).log().requires_grad_()
        loss=-(teacher*logits.log_softmax(0)).sum()
        grad=torch.autograd.grad(loss,logits)[0]
        expected=torch.tensor(probs,dtype=torch.float64)-teacher
        assert torch.allclose(grad,expected,atol=1e-15,rtol=0)
        result['soft_label_gradients'].append({'student':probs,'loss':loss.item(),'gradient':grad.tolist(),'max_error':(grad-expected).abs().max().item()})
    result['ffn']={'d':4096,'raw_width':8*4096//3,'aligned_width':11008,'swiglu_params':3*4096*11008,'plain_params':8*4096**2}
    result['ffn']['difference']=result['ffn']['swiglu_params']-result['ffn']['plain_params']
    result['resources']={'batch_tokens':4_000_000,'updates_at_1T':10**12//4_000_000,'updates_at_1_4T':14*10**11//4_000_000,'throughput_days':1.4e12/(2048*380*86400),'gpu_hours_days':1022362/(2048*24),'artificial_1000_gpu_hour_kwh':1000*.4*1.1,'rounded_13B_weight_gib':13e9*2/2**30}
    result['ranking_example']={'raw_winner':'A','ratio_winner':'B','log_ratios':[math.log(.3)-math.log(.6),math.log(.2)-math.log(.1)]}
    result['article_snippets']=[]
    source=ROOT/'research/reading/llama-drafts/papers/llama-1.md'
    snippets=re.findall(r'```python\n(.*?)```',source.read_text(encoding='utf-8'),re.S)
    assert len(snippets)==2
    for idx,code in enumerate(snippets,1):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):exec(compile(code,str(source)+f':snippet-{idx}','exec'),{})
        result['article_snippets'].append({'index':idx,'sha256':hashlib.sha256(code.encode()).hexdigest(),'stdout':out.getvalue()})
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=build()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2)
    print(json.dumps(result,ensure_ascii=False,indent=2))
