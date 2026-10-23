"""Bounded CPU diagnostics, including every implemented training family."""
import argparse,copy,traceback
import torch
from common import fresh,save,file_sha
from worlds import read_bundle,crop
import tiny_model as tm
import checkpointing as cp
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args();out=fresh(a.output);examples,refs,data_id=read_bundle(a.data);torch.set_num_threads(1);torch.manual_seed(143);es=[crop(examples[0],5),crop(examples[1],9)];b=tm.collate(es);checks=[];resumes=[];negative=[];parameters={}
def ok(name,**data):checks.append({'name':name,'passed':True,**data})
def grads(m):return {k:p.grad.detach().clone() if p.grad is not None else torch.zeros_like(p) for k,p in m.named_parameters() if p.requires_grad}
def graderr(x,y):return max((x[k]-y[k]).abs().max().item() for k in x)
def finite(m,name,fn,analytic,index=0):
    p=dict(m.named_parameters())[name];old=p.flatten()[index].item();values=[];eps=1e-6
    with torch.no_grad():
        for sign in [1,-1]:p.flatten()[index]=old+sign*eps;values.append(float(fn()))
        p.flatten()[index]=old
    numerical=(values[0]-values[1])/(2*eps);assert abs(numerical-analytic)<1e-6;ok('finite-difference-'+name,error=abs(numerical-analytic),analytic=analytic,numerical=numerical)
def run():
    for mode in ['joint','frozen','prompt']:
        torch.manual_seed(143);m=tm.ReferenceAR(mode).double().eval();parameters['AR-'+mode]={'total':sum(p.numel() for p in m.parameters()),'trainable':sum(p.numel() for p in tm.trainable(m))};y,h=m(b);loss=tm.mse(y,b['features'],b['valid']);tm.backward(loss);g=grads(m)
        assert all(torch.isfinite(v).all() for v in g.values()) and g['output.weight'].abs().sum()>0
        if mode=='joint':assert g['encoder.c1.weight'].abs().sum()>0
        if mode=='frozen':assert all(p.grad is None for p in m.encoder.parameters())
        ok('AR-'+mode+'-gradients',loss=float(loss.detach()))
        m.zero_grad(set_to_none=True)
        for e in es:
            bb=tm.collate([e]);tm.backward(tm.mse(m(bb)[0],bb['features'],bb['valid'],14*8))
        err=graderr(g,grads(m));assert err<1e-10;ok('AR-'+mode+'-global-denominator',error=err)
        if mode=='joint':
            m.zero_grad(set_to_none=True)
            for e in es:
                bb=tm.collate([e]);tm.backward(tm.mse(m(bb)[0],bb['features'],bb['valid'])/2)
            wrong=graderr(g,grads(m));assert wrong>1e-7;ok('wrong-local-mean-negative',difference=wrong)
            finite(m,'output.bias',lambda:tm.mse(m(b)[0],b['features'],b['valid']),g['output.bias'][0].item())
        with torch.no_grad():
            pb=tm.collate(es,pad=4,ref_pad=7);pb['reference'][~pb['reference_valid']]=999;yp,_=m(pb);err=(yp[:,:9][b['valid']]-y[b['valid']]).abs().max().item();assert err<1e-10;ok('AR-'+mode+'-padding',error=err)
            changed={k:v.clone() for k,v in b.items()};changed['features'][:,3:]+=10;yc,_=m(changed);err=(yc[:,:4]-y[:,:4]).abs().max().item();assert err<1e-10;ok('AR-'+mode+'-causal-no-future-leak',error=err)
    ar=tm.ReferenceAR().double().eval();one=tm.collate([es[0]]);poison={k:v.clone() for k,v in one.items()};poison['features']+=123
    with torch.no_grad():s1,_=ar.sample(one,3);s2,_=ar.sample(poison,3)
    assert torch.equal(s1,s2);ok('sampling-ignores-target-feature-values')
    for mode in ['plain','flow']:
        m=tm.LatentModel(mode).double();parameters['Latent-'+mode]={'total':sum(p.numel() for p in m.parameters()),'trainable':sum(p.numel() for p in m.parameters())};eps=tm.random_like(b,42,True);output=m(b['features'],eps);loss=tm.latent_loss(output,b);tm.backward(loss);g=grads(m);assert all(torch.isfinite(v).all() for v in g.values()) and g['enc.4.weight'].abs().sum()>0;ok('Latent-'+mode+'-gradients',loss=float(loss.detach()))
        finite(m,'enc.4.bias',lambda:tm.latent_loss(m(b['features'],eps),b),g['enc.4.bias'][4].item(),4)
        if mode=='flow':finite(m,'couplings.0.net.2.bias',lambda:tm.latent_loss(m(b['features'],eps),b),g['couplings.0.net.2.bias'][0].item())
        m.zero_grad(set_to_none=True)
        for i,e in enumerate(es):
            bb=tm.collate([e]);o=m(bb['features'],eps[i:i+1,:len(e['features'])]);tm.backward(tm.latent_loss(o,bb,(14*8,14)))
        err=graderr(g,grads(m));assert err<1e-10;ok('Latent-'+mode+'-separate-global-denominators',error=err)
        if mode=='flow':
            z=torch.tensor([.2,-.3,.5,.8],dtype=torch.float64,requires_grad=True);u,ld=m.transform(z);back,ild=m.transform(u,True);jac=torch.autograd.functional.jacobian(lambda q:m.transform(q)[0],z);sign,logdet=torch.linalg.slogdet(jac)
            assert (back-z).abs().max()<1e-12 and abs(float(ld+ild))<1e-12 and abs(float(ld-logdet))<1e-10;ok('coupling-inverse-and-full-Jacobian',inverse_error=float((back-z).abs().max().detach()),logdet_error=float((ld-logdet).abs().detach()),det_sign=float(sign))
    with torch.no_grad():_,condition=ar(b)
    flow=tm.LatentFlow().double();parameters['Flow']={'total':sum(p.numel() for p in flow.parameters()),'trainable':sum(p.numel() for p in flow.parameters())};clean=torch.zeros(2,9,4,dtype=torch.float64);x,t,v=tm.flow_example(clean,99);loss=tm.mse(flow(x,t,condition),v,b['valid']);tm.backward(loss);fg=grads(flow);assert fg['net.0.weight'].abs().sum()>0;finite(flow,'net.4.bias',lambda:tm.mse(flow(x,t,condition),v,b['valid']),fg['net.4.bias'][0].item());flow.zero_grad(set_to_none=True)
    for i,e in enumerate(es):tm.backward(tm.mse(flow(x[i:i+1],t[i:i+1],condition[i:i+1]),v[i:i+1],b['valid'][i:i+1],14*4))
    err=graderr(fg,grads(flow));assert err<1e-10;ok('Flow-global-denominator',error=err)
    # Each path has a longest contiguous run of3updates, then exact1+2 replay.
    for kind,mode in [('Encoder','default'),('AR','joint'),('AR','frozen'),('AR','prompt'),('Latent','plain'),('Latent','flow'),('Flow','default'),('PVC','default')]:
        torch.manual_seed(1430)
        if kind=='Encoder':model=tm.Classifier().double()
        elif kind=='AR':model=tm.ReferenceAR(mode).double()
        elif kind=='Latent':model=tm.LatentModel(mode).double()
        elif kind=='Flow':model=tm.LatentFlow().double()
        else:model=tm.Adaptation(copy.deepcopy(ar),torch.zeros(1,16,dtype=torch.float64),14).double()
        model.train();opt=tm.optimizer(model,1e-2 if kind=='PVC' else 3e-4);ctx={'stage':kind,'mode':mode,'scope':'three-step CPU diagnostic'};trajectory=[];snapshot=None;frozen_sha=cp.state_sha(model.ar) if kind=='PVC' else cp.state_sha(model.encoder) if kind=='AR' and mode=='frozen' else None
        def step(i):
            opt.zero_grad(set_to_none=True)
            if kind=='Encoder':value=torch.nn.functional.cross_entropy(model(b),b['voice'])
            elif kind=='AR':value=tm.mse(model(b)[0],b['features'],b['valid'])
            elif kind=='Latent':value=tm.latent_loss(model(b['features'],tm.random_like(b,143+i,True)),b)
            elif kind=='Flow':value=tm.mse(model(x,t,condition),v,b['valid'])
            else:value=tm.mse(model(b),b['features'],b['valid'])
            tm.backward(value);tm.update(opt,model);return {'step':i+1,'loss':float(value.detach()),'weights_sha256':cp.state_sha(model)}
        for i in range(3):
            trajectory.append(step(i))
            if i==0:snapshot=cp.checkpoint(model,opt,1,data_id,ctx)
        cp.restore(snapshot,model,opt,data_id,ctx);replay=[step(i) for i in range(1,3)];assert replay==trajectory[1:];assert all(s['step'].item()==1 for s in snapshot['optimizer']['state'].values())
        if frozen_sha:assert frozen_sha==cp.state_sha(model.ar if kind=='PVC' else model.encoder)
        resumes.append({'stage':kind,'mode':mode,'trajectory':trajectory,'exact_1_plus_2_replay':True,'snapshot_immutable':True,'frozen_weights_unchanged':bool(frozen_sha)})
        if kind=='PVC':parameters['PVC']={'total':sum(p.numel() for p in model.parameters()),'trainable':sum(p.numel() for p in tm.trainable(model))};assert parameters['PVC']['trainable']==16
        if kind=='Encoder':parameters['Encoder']={'total':sum(p.numel() for p in model.parameters()),'trainable':sum(p.numel() for p in tm.trainable(model))}
        def reject(name,mutate):
            bad=copy.deepcopy(snapshot);mutate(bad);before=cp.state_sha(model);rng=torch.get_rng_state().clone()
            try:cp.restore(bad,model,opt,data_id,ctx)
            except (ValueError,TypeError,KeyError):assert cp.state_sha(model)==before and torch.equal(rng,torch.get_rng_state());negative.append({'stage':kind,'mode':mode,'case':name,'rejected_before_mutation':True});return
            raise AssertionError(name)
        reject('bool-step',lambda o:o.update(step=True));reject('wrong-data',lambda o:o.update(data_id='0'*64));reject('wrong-lr',lambda o:o['optimizer']['param_groups'][0].update(lr=.123));reject('missing-weight',lambda o:o['weights'].pop(next(iter(o['weights']))));reject('changed-RNG',lambda o:o['rng'].__setitem__(0,int(o['rng'][0])^1))
    save(out/'results.json',{'passed':True,'data_id':data_id,'parameters':parameters,'checks':checks,'resumes':resumes,'checkpoint_negatives':negative,'calls':dict(tm.CALLS),'counter_scope':'Nested component counts are included within parent model calls;do not sum to top-level runs','longest_contiguous_updates_per_variant':3,'full_training':False,'real_speech_model':False,'dtype':'float64','torch':str(torch.__version__),'source_sha256':{n:file_sha(__file__.replace('check-model.py',n)) for n in ['tiny_model.py','checkpointing.py','check-model.py']}})
try:run()
finally:
    save(out/'execution.json',{'calls':dict(tm.CALLS),'results_written':(out/'results.json').exists(),'source_model_sha256':file_sha(__file__.replace('check-model.py','tiny_model.py'))});print({'checks':len(checks),'variants':len(resumes),'negative_checkpoints':len(negative),'calls':tm.CALLS})
