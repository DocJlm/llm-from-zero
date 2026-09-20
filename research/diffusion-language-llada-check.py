"""Bounded checks of read source functions with CPU stubs; never load model weights."""
from pathlib import Path
from fractions import Fraction as Q
from types import SimpleNamespace
import ast
import hashlib
import itertools
import json
import math
import re
import torch
import torch.nn.functional as F
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'.references/diffusion-language/repos/llada/9182493720ed723ef8031210d85959364e51cbe0'
torch.set_num_threads(1)
torch.manual_seed(91101)
def definitions(name):
    tree=ast.parse((SOURCE/name).read_text(encoding='utf8'))
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name!='main']
    namespace={'torch':torch,'F':F,'np':np}
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(SOURCE/name),'exec'),namespace)
    return namespace
g=definitions('generate.py')
l=definitions('get_log_likelihood.py')
class Stub:
    device=torch.device('cpu')
    config=SimpleNamespace(_name_or_path='bounded-fixture')
    def __init__(self):self.calls=[]
    def __call__(self,x,**kwargs):
        self.calls.append(x.clone())
        logits=torch.zeros((*x.shape,8),dtype=torch.float64)
        logits[:,:,2]=3+torch.arange(x.shape[1],dtype=torch.float64)/10
        return SimpleNamespace(logits=logits)
counts=g['get_num_transfer_tokens'](torch.tensor([[1]*7,[1]*5+[0]*2,[0]*7],dtype=torch.bool),4).tolist()
assert counts==[[2,2,2,1],[2,1,1,1],[0,0,0,0]]
model=Stub()
prompt=torch.tensor([[1,3]])
out=g['generate'](model,prompt,steps=4,gen_length=8,block_length=4,mask_id=7)
assert out.tolist()==[[1,3]+[2]*8] and len(model.calls)==4
mask_counts=[int((c==7).sum()) for c in model.calls]
assert mask_counts==[8,6,4,2]
try:
    g['generate'](Stub(),prompt,steps=1,gen_length=1,block_length=1,mask_id=7,cfg_scale=1.)
except UnboundLocalError as e:
    assert 'attention_mask_' in str(e)
    cfg_error=str(e)
else:raise AssertionError('Expected fixed-source CFG/None failure')
with_mask=Stub()
out=g['generate'](with_mask,prompt,attention_mask=torch.ones_like(prompt),steps=1,gen_length=1,block_length=1,mask_id=7,cfg_scale=1.)
assert out.tolist()==[[1,3,2]] and with_mask.calls[0].shape[0]==2
try:l['get_log_likelihood'](Stub(),torch.tensor([1]),torch.tensor([2]),mc_num=1,batch_size=16,mask_id=7)
except ZeroDivisionError as e:mc_error=str(e)
else:raise AssertionError('Expected unsupported MC/batch configuration failure')
score=l['get_log_likelihood'](Stub(),torch.tensor([1]),torch.tensor([2]),mc_num=1,batch_size=1,mask_id=7)
assert math.isfinite(score)

# A finite correlated distribution refutes joint independence, without a neural model.
exact={'AA':Q(1,2),'AB':Q(0),'BA':Q(0),'BB':Q(1,2)}
parallel={a+b:Q(1,4) for a,b in itertools.product('AB',repeat=2)}
tv=sum(abs(exact[k]-parallel[k]) for k in exact)/2
assert tv==Q(1,2)

# Integrating t^(l-1)*(1-t)^(L-l) equals the fixed-count estimator's subset coefficient.
coeff=[]
for length in range(1,8):
    for masked in range(1,length+1):
        integrated=Q(math.factorial(masked-1)*math.factorial(length-masked),math.factorial(length))
        fixed=Q(1,masked*math.comb(length,masked))
        assert integrated==fixed
        coeff.append({'length':length,'masked':masked,'coefficient':str(fixed)})

# Read exact guideline snippets, execute only with a tiny stub and explicit tensors.
blocks=re.findall(r'```angular2html\n(.*?)```',(SOURCE/'GUIDELINES.md').read_text(encoding='utf8'),re.S)
tree=ast.parse(blocks[0])
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef))
ns={'torch':torch,'F':F,'model':Stub(),'batch':{'input_ids':torch.tensor([[1,2,3]]),'prompt_lengths':torch.tensor([1])}}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'guideline-forward','exec'),ns)
guideline_errors=[]
for name in ['prompt_length','answer_length']:
    try:exec(compile(blocks[2],'guideline-SFT','exec'),ns)
    except NameError as e:
        assert e.name==name
        guideline_errors.append(name)
        ns[name]=torch.tensor([1]) if name=='prompt_length' else ns['answer_lengths']
    else:raise AssertionError('Expected literal guideline variable mismatch')
report={'scope':'AST-extracted read functions with CPU dummy logits; no HF imports/weights, original model inference, GPU or quality measurement.',
 'seed':91101,'transfer_counts':counts,'fixed_stub_call_mask_counts':mask_counts,
 'cfg_without_attention_mask_expected_error':cfg_error,'cfg_explicit_mask_batch_doubles':True,
 'mc1_batch16_expected_error':mc_error,'mc1_batch1_finite_score':score,
 'literal_sft_guideline_name_errors':guideline_errors,
 'paper_algorithm5_final_remasked_count':{'L':4,'s':0,'n_un':4,'problem':'Literal pseudocode remasks all L positions at final step.'},
 'finite_two_token_parallel_tv_from_exact':str(tv),'mask_subset_coefficients':coeff,
 'sources':[{'path':(SOURCE/n).relative_to(ROOT).as_posix(),'sha256':hashlib.sha256((SOURCE/n).read_bytes()).hexdigest()} for n in ['generate.py','get_log_likelihood.py','GUIDELINES.md']]}
with (ROOT/'research/reading/diffusion-language-llada-check-v1.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
print(json.dumps(report,ensure_ascii=False,indent=2))
