"""Source identities and original small arithmetic; no upstream import or model training."""
from pathlib import Path
from fractions import Fraction as F
import ast
import hashlib
import json
import math
import subprocess
import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'.references/merging-primary/model-soups-code'
REV='d5398f181ea51c5cd9d95ebacc6ea7132bb108ec'
assert subprocess.check_output(['git','-C',str(SRC),'rev-parse','HEAD'],text=True).strip()==REV
full=['main.py','utils.py','learned_bylayer.py','README.md','finetune.py','wise-ft-example.py',
      'datasets/imagenet.py','environment.md','datasets.md','environment.yml','LICENSE','zeroshot.py','datasets/common.py']
data=['imagenet_98_idxs.npy','individual_model_results.jsonl','uniform_soup_results.jsonl','greedy_soup_results.jsonl']
sources=[]
for name in full+data:
    raw=(SRC/name).read_bytes()
    canonical=subprocess.check_output(['git','-C',str(SRC),'show',REV+':'+name])
    assert raw==canonical or raw.replace(b'\r\n',b'\n')==canonical,name
    blob=hashlib.sha1(b'blob '+str(len(canonical)).encode()+b'\0'+canonical).hexdigest()
    expected=subprocess.check_output(['git','-C',str(SRC),'rev-parse',REV+':'+name],text=True).strip()
    assert blob==expected,name
    sources.append({'path':(SRC/name).relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                    'git_blob_sha1':blob,'git_canonical_sha256':hashlib.sha256(canonical).hexdigest(),
                    'checkout_crlf_conversion':raw!=canonical,
                    'read_scope':'full text read by root' if name in full else 'structured analysis only',
                    'lines':len(raw.decode('utf8').splitlines()) if name in full else None})
tree=ast.parse((SRC/'main.py').read_text(encoding='utf8'))
tests=[n for n in ast.walk(tree) if isinstance(n,ast.If) and isinstance(n.test,ast.Compare)
       and ast.unparse(n.test.left)=='held_out_val_accuracy']
assert len(tests)==1 and isinstance(tests[0].test.ops[0],ast.Gt)

idx=np.load(SRC/'imagenet_98_idxs.npy',allow_pickle=False)
assert idx.ndim==1 and set(np.unique(idx)).issubset({0,1})
idx_summary={'length':len(idx),'heldout':int(idx.sum()),'training':int((1-idx).sum()),'dtype':str(idx.dtype)}
db={name:[json.loads(line) for line in (SRC/name).read_text(encoding='utf8').splitlines()] for name in data[1:]}
individual=db[data[1]]
assert len(individual)==72 and len({x['model_name'] for x in individual})==72
fields=['ImageNetV2','ImageNetR','ImageNetSketch','ObjectNet','ImageNetA']
def row_summary(row):
    return {'model':row['model_name'],'selection':row['ImageNet2p'],'ImageNet':row['ImageNet'],
            'mean_five_shifts':sum(row[k] for k in fields)/5}
best=max(individual,key=lambda r:r['ImageNet2p'])
result_summary={'individual_count':len(individual),'first_record':row_summary(individual[0]),'selected_individual':row_summary(best),
                'uniform':row_summary(db[data[2]][0]),'greedy':row_summary(db[data[3]][0])}

# Exact integral identity for f(t)=t^2+2t^3, no numeric quadrature approximation.
kernel_checks=[]
for a in [F(1,4),F(1,2),F(3,4)]:
    left=(1-a)*(a*a+4*a**3)
    antiderivative=lambda t:2*t+5*t*t-4*t**3
    right=a*(antiderivative(F(1))-antiderivative(a))
    difference=3*a-(a*a+2*a**3)
    assert left+right==difference
    kernel_checks.append({'alpha':float(a),'ensemble_minus_soup':float(difference),'integral':float(left+right)})

# A concrete convex CE check: gradient at ensemble gives an upper, not lower bound.
loss=lambda z:math.log1p(math.exp(-z))
g=lambda z:-1/(1+math.exp(z))
difference=loss(1)-loss(0)
assert g(0)<difference<g(1)
convex={'actual_difference':difference,'gradient_at_soup_lower':g(0),'gradient_at_ensemble_upper':g(1)}

# Two functionally identical hidden-unit permutations, incompatible coordinate averaging.
def relu_model(x,a,b):return sum(bi*max(0,ai*x) for ai,bi in zip(a,b))
permutation=[]
for x in [-2.,-1.,0.,1.,2.]:
    first=relu_model(x,[1.,-1.],[1.,-1.])
    second=relu_model(x,[-1.,1.],[-1.,1.])
    merged=relu_model(x,[0.,0.],[0.,0.])
    assert first==second==x and merged==0
    permutation.append({'x':x,'first':first,'permuted':second,'mean_weights':merged})

# Real PyTorch shared storage, synthetic tensors only; no optimizer or saved model input.
class Tied(torch.nn.Module):
    def __init__(self,value):
        super().__init__()
        self.a=torch.nn.Parameter(torch.tensor([[value]],dtype=torch.float64))
        self.b=self.a
base=Tied(2.)
other=Tied(6.)
sd,td=base.state_dict(),other.state_dict()
assert sd['a'].data_ptr()==sd['b'].data_ptr()
with torch.no_grad():
    for key in sd:sd[key].mul_(.5).add_(td[key],alpha=.5)
assert base.a.item()==5. and (.5*2+.5*6)==4.
safe={key:.5*torch.tensor([[2.]],dtype=torch.float64)+.5*td[key] for key in td}
fresh=Tied(2.);fresh.load_state_dict(safe)
assert fresh.a.item()==4.
assert .5*(1*1)+.5*(-1*-1)==1 and ((1-1)/2)*((1-1)/2)==0
assert abs((60.2-58.8)-1.4)<1e-12

report={'allPassed':True,'scope':'Original arithmetic and fixed source/data inspection only; no upstream execution, weights download or training',
        'source_commit':REV,'sources':sources,'source_files_fully_read':len(full),'source_lines_fully_read':sum(x['lines'] or 0 for x in sources),
        'greedy_code_acceptance':'strict greater-than; paper Algorithm1 uses greater-or-equal',
        'index_summary':idx_summary,'saved_author_results_not_rerun':result_summary,'exact_cubic_kernel':kernel_checks,
        'convex_bound':convex,'permutation_counterexample':permutation,
        'alias_mean':{'initial':2,'other':6,'desired_mean':4,'naive_two_alias_updates':5,'out_of_place_mean_then_load':4},
        'lora_factor_example':{'mean_of_products':1,'product_of_means':0},'table5_cola_printed_values_delta':60.2-58.8}
for path,value in [('research/manifests/merging-primary-source.json',{'commit':REV,'date':'2026-09-20','sources':sources}),
                   ('research/reading/merging-primary-source-probe.json',report)]:
    with (ROOT/path).open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
print(json.dumps({k:v for k,v in report.items() if k not in ['sources','permutation_counterexample']},ensure_ascii=False,indent=2))
