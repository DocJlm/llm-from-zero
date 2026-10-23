import argparse,copy
import torch
from common import fresh,save,digest
from bundle import read_bundle,crop
import tiny_model as tm
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--codebooks',required=True);p.add_argument('--output',required=True);a=p.parse_args()
ws,examples,books,data_id=read_bundle(a.data,a.codebooks);train=[e for e in examples if e['split']=='train'];es=[crop(train[0],frames=6),crop(train[1],frames=9)];batch=tm.collate(es);torch.set_num_threads(1);torch.manual_seed(142);ar=tm.HierarchicalAR().double().eval();checks=[]
def ok(name,**kw):checks.append({'name':name,'passed':True,**kw})
def grads(m):return {k:p.grad.clone() if p.grad is not None else torch.zeros_like(p) for k,p in m.named_parameters()}
def grad_error(a,b):return max((a[k]-b[k]).abs().max().item() for k in a)
pred,states=ar(batch);loss=tm.ar_loss(pred,batch);tm.backward(loss);reference=grads(ar)
for name in ['text.weight','heads.0.weight','heads.7.weight','code_embeddings.7.weight','global_blocks.0.attn.in_proj_weight','local_blocks.0.attn.in_proj_weight']:assert reference[name].abs().sum()>0,name
ok('AR-finite-routed-gradients',loss=float(loss.detach()))
ar.zero_grad(set_to_none=True);totals=(15,105)
for e in es:b=tm.collate([e]);tm.backward(tm.ar_loss(ar(b)[0],b,totals))
err=grad_error(reference,grads(ar));assert err<1e-10;ok('AR-global-denominator-microbatches',max_gradient_error=err)
ar.zero_grad(set_to_none=True)
for e in es:b=tm.collate([e]);tm.backward(tm.ar_loss(ar(b)[0],b)/2)
wrong=grad_error(reference,grads(ar));assert wrong>1e-6;ok('AR-wrong-mean-negative',difference=wrong)
with torch.no_grad():
    padded=tm.collate(es,pad=4);outputs=ar(padded)[0];err=max((z[:,:9][batch['valid']]-p[batch['valid']]).abs().max().item() for z,p in zip(outputs,pred));assert err<1e-10;ok('AR-padding',max_error=err)
    changed={k:v.clone() for k,v in batch.items()};changed['codes'][:,4:]=(changed['codes'][:,4:]+1)%8;outputs=ar(changed)[0];err=max((z[:,:4]-p[:,:4]).abs().max().item() for z,p in zip(outputs,pred));assert err<1e-10;ok('AR-time-causality',max_prefix_error=err)
    changed={k:v.clone() for k,v in batch.items()};changed['codes'][:,2,7]=(changed['codes'][:,2,7]+1)%8;outputs,h=ar(changed);err=max((z[:,2]-p[:,2]).abs().max().item() for z,p in zip(outputs,pred));hidden_error=(h[:,2]-states[:,2]).abs().max().item();assert err<1e-10 and hidden_error<1e-10;ok('AR-depth-causality-no-code7-leak',max_error=err,max_hidden_error=hidden_error,atol=1e-10)
def finite_difference(model,name,objective,analytic):
    param=dict(model.named_parameters())[name];old=param[0].item();values=[];epsilon=1e-6
    with torch.no_grad():
        for sign in [1,-1]:param[0]=old+sign*epsilon;values.append(float(objective()))
        param[0]=old
    numerical=(values[0]-values[1])/(2*epsilon);assert abs(numerical-analytic)<1e-6;ok('finite-difference',parameter=name,numerical=numerical,analytic=analytic,error=abs(numerical-analytic))
finite_difference(ar,'heads.0.bias',lambda:tm.ar_loss(ar(batch)[0],batch),reference['heads.0.bias'][0].item())
fixed=states.detach();flow=tm.FeatureFlow().double().eval();noisy,t,target=tm.flow_example(batch,143);prediction=flow(noisy,t,fixed,batch['valid']);loss=tm.flow_loss(prediction,target,batch['valid']);tm.backward(loss);fg=grads(flow)
for name in ['layer_logits','condition.weight','output.weight']:assert fg[name].abs().sum()>0,name
ok('Flow-finite-fusion-gradients',loss=float(loss.detach()))
flow.zero_grad(set_to_none=True)
for i in range(2):tm.backward(tm.flow_loss(flow(noisy[i:i+1],t[i:i+1],fixed[i:i+1],batch['valid'][i:i+1]),target[i:i+1],batch['valid'][i:i+1],15*8))
err=grad_error(fg,grads(flow));assert err<1e-10;ok('Flow-global-denominator-microbatches',max_gradient_error=err)
with torch.no_grad():
    pp=flow(torch.nn.functional.pad(noisy,(0,0,0,4)),t,torch.nn.functional.pad(fixed,(0,0,0,0,0,4)),torch.nn.functional.pad(batch['valid'],(0,4)));err=(pp[:,:9][batch['valid']]-prediction[batch['valid']]).abs().max().item();assert err<1e-10;ok('Flow-padding',max_error=err)
finite_difference(flow,'output.bias',lambda:tm.flow_loss(flow(noisy,t,fixed,batch['valid']),target,batch['valid']),fg['output.bias'][0].item())
parameters={'AR':sum(p.numel() for p in ar.parameters()),'Flow':sum(p.numel() for p in flow.parameters())};resumes=[];negative=[]
training_batches=[tm.collate([crop(train[2*i+j],frames=6+2*j+i) for j in range(2)]) for i in range(3)]
with torch.no_grad():frozen_states=[ar(b)[1].detach() for b in training_batches]
for kind in ['AR','Flow']:
    torch.manual_seed(1420);model=(tm.HierarchicalAR() if kind=='AR' else tm.FeatureFlow()).double().train();opt=tm.optimizer(model);ctx={'kind':'three-step-diagnostic','stage':kind,'codebook_id':books['codebook_id']};trajectory=[];snapshots={}
    def step(i):
        b=training_batches[i];opt.zero_grad(set_to_none=True)
        if kind=='AR':value=tm.ar_loss(model(b)[0],b)
        else:
            x,t,v=tm.flow_example(b,900+i);value=tm.flow_loss(model(x,t,frozen_states[i],b['valid']),v,b['valid'])
        tm.backward(value);tm.update(opt,model);return {'step':i+1,'loss':float(value.detach()),'weights_sha256':tm.state_sha(model)}
    for i in range(3):
        trajectory.append(step(i))
        if i<2:snapshots[i+1]=tm.checkpoint(model,opt,i+1,data_id,ctx)
    replays=[]
    for at in [1,2]:
        tm.restore(snapshots[at],model,opt,data_id,ctx);actual=[step(i) for i in range(at,3)];assert actual==trajectory[at:];assert all(v['step'].item()==at for v in snapshots[at]['optimizer']['state'].values());replays.append({'resume_after':at,'exact_equal':True,'replayed':actual})
    resumes.append({'stage':kind,'trajectory':trajectory,'replays':replays,'snapshot_immutable':True})
    def reject(name,mutate):
        obj=copy.deepcopy(snapshots[1]);mutate(obj);before=tm.state_sha(model)
        try:tm.restore(obj,model,opt,data_id,ctx)
        except (ValueError,TypeError,KeyError) as e:assert tm.state_sha(model)==before;negative.append({'stage':kind,'case':name,'rejected':True,'error':str(e)});return
        raise AssertionError(name)
    reject('bool-step',lambda x:x.update(step=True));reject('bool-schema',lambda x:x.update(schema=True));reject('wrong-data',lambda x:x.update(data_id='0'*64));reject('wrong-codebook',lambda x:x['context'].update(codebook_id='0'*64));reject('wrong-kind',lambda x:x['config'].update(kind='Other'));reject('missing-weight',lambda x:x['weights'].pop(next(iter(x['weights']))));reject('wrong-lr',lambda x:x['optimizer']['param_groups'][0].update(lr=.1));reject('bool-optimizer-id',lambda x:x['optimizer']['param_groups'][0]['params'].__setitem__(0,False));reject('changed-RNG',lambda x:x['rng'].__setitem__(0,int(x['rng'][0])^1))
out=fresh(a.output);save(out/'results.json',{'passed':True,'parameters':parameters,'checks':checks,'resumes':resumes,'checkpoint_negative_cases':negative,'calls':dict(tm.CALLS),'counter_scope':'Component global/local counters include calls inside AR_forward;do not sum them as separate top-level model runs','longest_contiguous_updates_per_stage':3,'full_training':False,'neural_music3_calls':0,'GPU_calls':0,'torch':torch.__version__,'dtype':'float64','threads':1,'data_id':data_id,'codebook_id':books['codebook_id']});print({'parameters':parameters,'calls':tm.CALLS,'checks':len(checks),'bad_checkpoints':len(negative)})
