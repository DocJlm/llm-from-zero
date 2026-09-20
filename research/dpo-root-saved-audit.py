"""Independent protocol/loss/autograd audit of the saved Lab55 result, without its helpers."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import sys
import torch
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/55-dpo'
data=json.loads((LAB/'fixture.json').read_text(encoding='utf8'))
saved=json.loads((LAB/'outputs/cpu-formal-identity-v2/report.json').read_text(encoding='utf8'))
assert hashlib.sha256((LAB/'outputs/cpu-formal-identity-v2/report.json').read_bytes()).hexdigest()=='cc5281bda7c31f56a4987cad1214ac1fded0c7dce92a76c2f880433d1af83b3c'
source=ROOT/'labs/28-transformer-block/decoder.py'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1'
spec=importlib.util.spec_from_file_location('_root_dpo_decoder',source)
mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
torch.set_num_threads(1)
config=mod.Config(vocab_size=10,context=8,width=8,heads=2,hidden=16,layers=1,eps=1e-5,tie_weights=False)
policy=mod.TinyDecoder(config).eval()
policy.load_state_dict({k:torch.tensor(v,dtype=torch.float64) for k,v in saved['parameters']['before'].items()})
reference=copy.deepcopy(policy)
reference.load_state_dict({k:torch.tensor(v,dtype=torch.float64) for k,v in saved['parameters']['reference'].items()})
reference.requires_grad_(False)
inputs=[];targets=[]
for response in ['chosen','rejected']:
    for pair in data['pairs']:
        prompt=data['prompts'][pair['prompt']]
        answer=data['responses'][pair[response]]
        pad=8-len(prompt)-len(answer)
        inputs.append(prompt+answer+[0]*pad)
        targets.append([-100]*len(prompt)+answer+[-100]*pad)
assert inputs==data['input_ids'] and targets==data['labels_unshifted']
inputs=torch.tensor(inputs,dtype=torch.long)
targets=torch.tensor(targets,dtype=torch.long)[:,1:]
def objective(model):
    logits=model(inputs)[:,:-1]
    # Separate CE route instead of the author's log_softmax/gather DPO helper.
    nll=F.cross_entropy(logits.transpose(1,2),targets,ignore_index=-100,reduction='none').sum(1)
    with torch.no_grad():
        ref_nll=F.cross_entropy(reference(inputs)[:,:-1].transpose(1,2),targets,ignore_index=-100,reduction='none').sum(1)
    margin=.5*(-nll[:4]+nll[4:]+ref_nll[:4]-ref_nll[4:])
    return F.binary_cross_entropy_with_logits(margin,torch.ones_like(margin)),margin
loss,margin=objective(policy);loss.backward()
assert abs(loss.item()-saved['before']['loss'])<2e-12
grad_error=0.;update_error=0.;count=0
for name,p in policy.named_parameters():
    expected=torch.tensor(saved['parameters']['gradients'][name],dtype=torch.float64)
    grad_error=max(grad_error,(p.grad-expected).abs().max().item())
    after=torch.tensor(saved['parameters']['after'][name],dtype=torch.float64)
    update_error=max(update_error,(p-.05*p.grad-after).abs().max().item())
    count+=p.numel()
assert count==840 and grad_error<2e-12 and update_error<2e-12
assert all(p.grad is None for p in reference.parameters())

# Four new directions, not another run of the author's coordinate differences.
base={k:p.detach().clone() for k,p in policy.named_parameters()}
direction_results=[]
for k in range(4):
    directions={name:((torch.arange(p.numel(),dtype=torch.float64).reshape(p.shape)+k*3)%11-5)/31
                for name,p in policy.named_parameters()}
    analytic=sum((p.grad*directions[name]).sum().item() for name,p in policy.named_parameters())
    vals=[];h=3e-6
    for sign in [1,-1]:
        with torch.no_grad():
            for name,p in policy.named_parameters():p.copy_(base[name]+sign*h*directions[name])
            vals.append(objective(policy)[0].item())
    numerical=(vals[0]-vals[1])/(2*h)
    error=abs(numerical-analytic)
    assert error<2e-8
    direction_results.append({'direction':k,'analytic':analytic,'numerical':numerical,'absolute_error':error})
with torch.no_grad():
    for name,p in policy.named_parameters():p.copy_(base[name])

first=json.loads((LAB/'outputs/cpu-formal/report.json').read_text(encoding='utf8'))
for key in ['before','after','parameters','microbatches','dependencies','beta_probe','finite_examples']:
    assert first[key]==saved[key],key
report={'allPassed':True,'scope':'Raw fixture reconstruction plus independent CE/BCE loss route on fixed inherited Lab28 network; no author Lab55 helper imports, no fresh formal training',
        'coordinates':count,'logit_rows_scored':int((targets!=-100).sum()),'loss':loss.item(),'margins':margin.detach().tolist(),
        'maximum_gradient_error':grad_error,'maximum_sgd_update_error':update_error,'directions':direction_results,
        'source_identity_fix_all_declared_numeric_fields_unchanged':True,'reference_no_grad':True,
        'upstream_whole_model_independence':'Network module is the same already-reviewed Lab28; this audit independently verifies new protocol/loss and four directions, not a new decoder implementation.'}
with (ROOT/'research/reading/dpo-root-saved-audit.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
print(json.dumps(report,ensure_ascii=False,indent=2))
