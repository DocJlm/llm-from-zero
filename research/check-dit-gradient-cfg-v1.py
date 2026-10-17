"""Complete only the two pending checks after the recorded FP64 dtype mismatch."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util
import hashlib
import json
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/dit-gradient-cfg-check-v1.json'
assert not OUT.exists()
previous=ROOT/'research/dit-components-check-v1.json'
old=json.loads(previous.read_text(encoding='utf-8'))
assert not old['passed'] and len(old['checks'])==10 and old['illustrative_updates']==0
report={'started_at':datetime.now(timezone.utc).isoformat(),
        'scope':'only pending tiny-model gradient and controlled CFG checks; earlier ten not rerun',
        'previous_failure':{'path':previous.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(previous.read_bytes()).hexdigest()},
        'precision_change':'original FP32 full-model path; no upstream code change',
        'checks':[],'tiny_dit_instances':0,'illustrative_updates':0,'full_training_runs':0,'gpu_used':False,'weights_downloaded':False}
try:
    import torch
    torch.set_num_threads(1);torch.manual_seed(271828)
    source=ROOT/'.references/multimodal-dit/primary-v1/repo/models.py'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='1b8031a1340a3d1045c0bdb382334068f5f20e32edf67b3e6aba961ba91846ca'
    spec=importlib.util.spec_from_file_location('dit_gradient_fp32',source)
    dit=importlib.util.module_from_spec(spec);spec.loader.exec_module(dit)
    model=dit.DiT(input_size=4,patch_size=2,in_channels=2,hidden_size=16,depth=2,
                  num_heads=4,num_classes=3,class_dropout_prob=.1,learn_sigma=True).eval()
    report['tiny_dit_instances']=1
    for block in model.blocks:block.attn.fused_attn=False
    inp=torch.linspace(-1,1,64).reshape(2,2,4,4)
    times=torch.tensor([0,7]);classes=torch.tensor([0,1])
    identities=[]
    def hook(module,args,out):identities.append(torch.equal(args[0],out))
    hooks=[block.register_forward_hook(hook) for block in model.blocks]
    initial=model(inp,times,classes)
    for h in hooks:h.remove()
    assert identities==[True,True] and torch.count_nonzero(initial)==0 and list(initial.shape)==[2,4,4,4]
    target=torch.linspace(-.9,.7,128).reshape_as(initial)
    trace=[];report['gradient_trace']=trace
    for step in range(3):
        model.zero_grad(set_to_none=True)
        loss=(model(inp,times,classes)-target).square().mean();loss.backward()
        def gn(p):return 0. if p.grad is None else float(p.grad.norm())
        row={'step':step,'loss':float(loss.detach()),'head':gn(model.final_layer.linear.weight),
             'gate_weight':gn(model.blocks[0].adaLN_modulation[-1].weight),
             'attention_qkv':gn(model.blocks[0].attn.qkv.weight),'mlp_first':gn(model.blocks[0].mlp.fc1.weight)}
        trace.append(row)
        if step==0:assert row['head']>0 and row['gate_weight']==row['attention_qkv']==row['mlp_first']==0,row
        if step==1:assert row['gate_weight']>0 and row['attention_qkv']==row['mlp_first']==0,row
        if step==2:assert row['attention_qkv']>0 and row['mlp_first']>0,row
        with torch.no_grad():
            for p in model.parameters():
                if p.grad is not None:p.add_(p.grad,alpha=-.01)
        report['illustrative_updates']+=1
    report['checks'].append({'name':'identity_blocks_zero_head_and_staged_gradient','passed':True,
                             'initial_identities':identities,'initial_output_all_zero':True,
                             'scope':'three tiny-array SGD updates; not diffusion task training'})

    captured={}
    cond=torch.tensor([1,2,3,4,.1,.2,.3,.4]);null=torch.tensor([.5,1,1.5,2,-.1,-.2,-.3,-.4])
    def controlled_forward(x,t,y):
        captured['duplicated_first_half']=torch.equal(x[:2],x[2:])
        return torch.stack([cond,cond,null,null]).reshape(4,8,1,1)
    fake=SimpleNamespace(forward=controlled_forward,in_channels=4)
    cfg=dit.DiT.forward_with_cfg(fake,torch.arange(16.).reshape(4,4,1,1),torch.zeros(4,dtype=torch.long),
                               torch.tensor([0,1,1000,1000]),3)
    assert captured['duplicated_first_half'] and torch.equal(cfg[0,:,0,0],torch.tensor([2,4,6,4,.1,.2,.3,.4]))
    assert torch.equal(cfg[2,3:,0,0],null[3:])
    report['checks'].append({'name':'actual_cfg_wrapper_guides_first_three_only','passed':True,
                             'conditional_output':cfg[0,:,0,0].tolist(),'unconditional_rest':cfg[2,3:,0,0].tolist(),
                             'scope':'controlled callback with original C4 convention, not sampling'})
    report['torch']=torch.__version__;report['passed']=True
except Exception as exc:
    report['passed']=False;report['failure']={'error':repr(exc),'traceback':traceback.format_exc()}
finally:
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(report['checks']),
                  'illustrative_updates':report['illustrative_updates'],'report':OUT.relative_to(ROOT).as_posix()}))
if not report['passed']:raise SystemExit(1)
