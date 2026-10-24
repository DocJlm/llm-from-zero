"""Independent layout/gradient/information-path checks, not learning results."""
from pathlib import Path
import argparse,copy,hashlib,json
import numpy as np
import torch
from protocol import encode,prompt,write_json,file_sha,ROOT
from model import BoatFlow,DEFAULT_CONFIG,patchify,unpatchify,condition_inputs,flow_input,loss_parts
def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(1);torch.manual_seed(152)
    checks=[];calls={'entries':0,'completed':0,'autograd_calls':0,'optimizer_updates':0,'default_completed':0}
    def check(name,ok):assert bool(ok),name;checks.append(name)
    def enter(*_):calls['entries']+=1
    def call(model,*args,**kwargs):
        value=model(*args,**kwargs);calls['completed']+=1
        if model.config['width_dim']==48:calls['default_completed']+=1
        return value
    z=torch.arange(2*3*2*4*4,dtype=torch.float64).reshape(2,3,2,4,4);patched=patchify(z,2)
    oracle=np.stack([np.stack([z[b,:,f,y:y+2,x:x+2].numpy().reshape(-1) for f in range(2) for y in [0,2] for x in [0,2]]) for b in range(2)])
    check('patch_order_matches_independent_loop',np.array_equal(patched.numpy(),oracle))
    check('unpatchify_exact_inverse',torch.equal(unpatchify(patched,2,4,4,2),z))
    target=torch.randn(2,3,5,16,16,dtype=torch.float64);noise=torch.randn_like(target);time=torch.tensor([0.,1.],dtype=torch.float64)
    xt,ut=flow_input(target,noise,time)
    check('flow_clean_future_at_zero',torch.equal(xt[0,:,1:],target[0,:,1:]))
    check('flow_noise_future_at_one',torch.equal(xt[1,:,1:],noise[1,:,1:]))
    check('first_placeholder_never_leaks_clean_target',torch.equal(xt[:,:,0],noise[:,:,0]))
    check('velocity_noise_minus_data',torch.equal(ut,noise-target))
    source=torch.rand(2,3,16,16,dtype=torch.float64)*.8-.4;time=torch.tensor([.3,.7],dtype=torch.float64)
    for arm in ['text','replace','concat']:
        data,t=condition_inputs(xt,source,time,arm)
        check(arm+'_same_seven_channel_shape',tuple(data.shape)==(2,7,5,16,16))
        check(arm+'_future_time_unchanged',torch.equal(t[:,1:],time[:,None].expand(2,4)))
        if arm=='replace':check('replacement_first_clean_and_time_zero',torch.equal(data[:,:3,0],source) and not t[:,0].any() and not data[:,3:].any())
        elif arm=='concat':check('concat_only_first_image_and_mask',torch.equal(data[:,3:6,0],source) and torch.all(data[:,6,0]==1) and not data[:,3:,1:].any() and torch.all(t[:,0]==1))
        else:check('text_no_extra_condition',not data[:,3:].any() and torch.all(t[:,0]==1))
    cfg={**DEFAULT_CONFIG,'height':16,'width':16,'frames':5,'width_dim':24,'layers':1,'ff_dim':48}
    model=BoatFlow(cfg).double().eval();model.register_forward_pre_hook(enter)
    tokens=torch.tensor([encode(prompt(1,-1)),encode(prompt(-1,1))],dtype=torch.long)
    baseline={}
    for arm in ['text','replace','concat']:
        y=call(model,xt,source,tokens,time,arm);other=call(model,xt,-source,tokens,time,arm)
        baseline[arm]=y.detach();check(arm+'_finite_shape',tuple(y.shape)==tuple(xt.shape) and torch.isfinite(y).all())
        check(arm+'_source_information_path',torch.equal(y,other) if arm=='text' else (y-other).abs().max()>1e-7)
    xg=xt.clone().requires_grad_();sg=source.clone().requires_grad_()
    features=call(model,xg,sg,tokens,time,'concat',return_features=True);probe=torch.arange(24,dtype=torch.float64)
    gx,gs=torch.autograd.grad((features['text_hidden']*probe).sum(),[xg,sg]);calls['autograd_calls']+=1
    check('text_prefix_cannot_read_video_or_image',not gx.any() and not gs.any())
    fd=[]
    for arm in ['replace','concat']:
        sc=source.clone().requires_grad_();yy=call(model,xt,sc,tokens,time,arm);objective=yy[:,:,1:].square().mean();gradient=torch.autograd.grad(objective,sc)[0];calls['autograd_calls']+=1
        check(arm+'_future_has_source_gradient',gradient.abs().max()>1e-8)
        index=int(gradient.abs().reshape(-1).argmax());eps=1e-5;a=source.clone();b=source.clone();a.reshape(-1)[index]+=eps;b.reshape(-1)[index]-=eps
        ya=call(model,xt,a,tokens,time,arm)[:,:,1:].square().mean();yb=call(model,xt,b,tokens,time,arm)[:,:,1:].square().mean();numeric=float((ya-yb)/(2*eps));analytic=float(gradient.reshape(-1)[index])
        check(arm+'_source_gradient_finite_difference',abs(numeric-analytic)<1e-8);fd.append({'arm':arm,'index':index,'analytic':analytic,'numeric':numeric})
    singles=torch.cat([call(model,xt[i:i+1],source[i:i+1],tokens[i:i+1],time[i:i+1],'concat') for i in range(2)])
    check('batch_equals_separate_requests',torch.allclose(singles,baseline['concat'],atol=1e-11,rtol=1e-10))
    padded=tokens.clone();padded[:,7]=2;padded[:,8]=0;before=call(model,xt,source,padded,time,'concat');pad_model=copy.deepcopy(model)
    with torch.no_grad():pad_model.text.weight[0]+=50
    after=call(pad_model,xt,source,padded,time,'concat');check('padding_embedding_cannot_affect_video',torch.equal(before,after))
    permutation=[0,2,1,3,4];permuted=call(model,xt[:,:,permutation],source,tokens,time,'concat')[:,:,permutation]
    check('temporal_positions_break_frame_shuffle_equivariance',(permuted-baseline['concat']).abs().max()>1e-7)
    # Independent analytic loss derivative; first-frame output has exactly zero gradient.
    pred=torch.randn_like(xt,requires_grad=True);target_v=torch.randn_like(xt);mask=torch.zeros(2,5,16,16,dtype=torch.bool);mask[:,:,3:5,4:7]=True
    numerator,denominator=loss_parts(pred,target_v,mask);loss=numerator/denominator;grad=torch.autograd.grad(loss,pred)[0];calls['autograd_calls']+=1
    weight=1+31*mask[:,None,1:].double();expected=torch.zeros_like(pred);expected[:,:,1:]=2*(pred.detach()[:,:,1:]-target_v[:,:,1:])*weight/denominator
    check('weighted_loss_matches_analytic_derivative',torch.allclose(grad,expected,atol=1e-14,rtol=1e-12))
    check('first_frame_excluded_from_loss',not grad[:,:,0].any())
    full=copy.deepcopy(model);micro=copy.deepcopy(model);full.zero_grad(set_to_none=True);micro.zero_grad(set_to_none=True)
    y=call(full,xt,source,tokens,time,'concat');n,d=loss_parts(y,target_v,mask);(n/d).backward();calls['autograd_calls']+=1
    for i in range(2):
        y=call(micro,xt[i:i+1],source[i:i+1],tokens[i:i+1],time[i:i+1],'concat');n,_=loss_parts(y,target_v[i:i+1],mask[i:i+1]);(n/d.detach()).backward();calls['autograd_calls']+=1
    check('global_denominator_microbatch_gradients_match',all(torch.allclose(p.grad,q.grad,atol=1e-10,rtol=1e-8) for p,q in zip(full.parameters(),micro.parameters())))
    bad=[('source_shape',xt,source[:,:,:-1],tokens,time,'concat'),('bad_time',xt,source,tokens,time+2,'concat'),('bad_arm',xt,source,tokens,time,'unknown'),('bad_token',xt,source,tokens+50,time,'concat')]
    nan=xt.clone();nan[0,0,0,0,0]=float('nan');bad.append(('nonfinite',nan,source,tokens,time,'concat'))
    for name,*args in bad:
        try:call(model,*args)
        except ValueError:check(name+'_rejected',True)
        else:raise AssertionError(name)
    default=BoatFlow().eval();default.register_forward_pre_hook(enter);nparams=sum(p.numel() for p in default.parameters());check('default_parameter_count_74256',nparams==74256)
    with torch.no_grad():
        result=call(default,torch.zeros(1,3,13,32,32),torch.zeros(1,3,32,32),tokens[:1],torch.tensor([.5]),'concat')
    check('default_model_shape_finite',tuple(result.shape)==(1,3,13,32,32) and torch.isfinite(result).all())
    report={'passed':True,'checks':len(checks),'check_names':checks,'calls':calls,'parameters':nparams,'finite_difference':fd,'scope':'Original model and tensors only; no optimizer, learning score or upstream model run','source_files':[{'path':p.name,'sha256':file_sha(p)} for p in [ROOT/'model.py',ROOT/'model-spec-v1.json',ROOT/'protocol.py']],'torch':torch.__version__}
    write_json(out/'report.json',report);print({k:report[k] for k in ['passed','checks','calls','parameters']})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);run(p.parse_args().out)
