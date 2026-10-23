from pathlib import Path
import argparse,copy,math
import torch
from common import load,read_lines,fresh,save,digest
from worlds import validate_dataset
import tiny_model as tm
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args();d=Path(a.data)
worlds=read_lines(d/'worlds.jsonl');requests=read_lines(d/'requests.jsonl');validate_dataset(worlds,requests);data_id=digest({'worlds':worlds,'requests':requests})
by_id={w['id']:w for w in worlds};train=[r for r in requests if r['split']=='train'];selected=[next(r for r in train if r['mode']==mode) for mode in ['both','reference']]
examples=[tm.prepare(by_id[r['world_id']],r,141+i) for i,r in enumerate(selected)]
# Artificial unequal target masks diagnose global denominators; original dataset remains unchanged.
short=examples[0];vrows=short['video'].nonzero().flatten()[-16:];arows=short['audio'].nonzero().flatten()[-4:]
for key,indices in [('video',vrows),('audio',arows)]:short[key][indices]=False;short['valid'][indices]=False
batch=tm.collate(examples);totals=tm.denominators(batch);torch.set_num_threads(1);torch.manual_seed(141);m=tm.TinyAV().double().eval();checks=[]
def ok(name,**data):checks.append({'name':name,'passed':True,**data})
def grads(model):return {k:v.grad.clone() if v.grad is not None else torch.zeros_like(v) for k,v in model.named_parameters()}
pred=m(batch);value=tm.loss(pred,batch);tm.backward(value);reference=grads(m)
for key in ['video_in.weight','audio_in.weight','text.weight','video_out.weight','audio_out.weight']:assert reference[key].abs().sum()>0
ok('finite-loss-and-modality-gradients',loss=float(value.detach()),denominators=totals)
m.zero_grad(set_to_none=True)
for e in examples:
    b=tm.collate([e]);tm.backward(tm.loss(m(b),b,totals))
micro=grads(m);error=max((micro[k]-reference[k]).abs().max().item() for k in reference);assert error<1e-10;ok('global-denominator-microbatch-equivalence',max_gradient_error=error)
m.zero_grad(set_to_none=True)
for e in examples:
    b=tm.collate([e]);tm.backward(tm.loss(m(b),b)/2)
wrong=grads(m);difference=max((wrong[k]-reference[k]).abs().max().item() for k in reference);assert difference>1e-6;ok('wrong-mean-negative-control',gradient_difference=difference)
with torch.no_grad():
    extra=tm.collate(examples,pad_extra=17);padded=m(extra);padding_error=(padded[:,:pred.shape[1]][batch['valid']]-pred[batch['valid']]).abs().max().item();assert padding_error<1e-10
ok('padding-invariance',max_output_error=padding_error)
for name in ['video_out.bias','audio_out.bias']:
    parameter=dict(m.named_parameters())[name];old=float(parameter[0].detach());eps=1e-6;vals=[]
    with torch.no_grad():
        for sign in [1,-1]:parameter[0]=old+sign*eps;vals.append(float(tm.loss(m(batch),batch)))
        parameter[0]=old
    fd=(vals[0]-vals[1])/(2*eps);analytic=reference[name][0].item();assert abs(fd-analytic)<1e-6;ok('finite-difference',parameter=name,numerical=fd,analytic=analytic,error=abs(fd-analytic))
for e in examples:
    fixed=~(e['video']|e['audio']);fixed=e['valid']&fixed;assert torch.equal(e['x'][fixed],e['clean'][fixed])
ok('clean-conditioning-not-noised')
torch.manual_seed(414);m=tm.TinyAV().double().train();opt=tm.optimizer(m);context={'kind':'three-step-diagnostic','seed':414,'batch':2};snapshots={};trajectory=[]
def step(i):
    rs=train[i*2:i*2+2];es=[tm.prepare(by_id[r['world_id']],r,7000+i*100+j) for j,r in enumerate(rs)];b=tm.collate(es);opt.zero_grad(set_to_none=True);v=tm.loss(m(b),b);tm.backward(v);tm.update(opt,m);return {'step':i+1,'loss':float(v.detach()),'weights_sha256':tm.state_sha(m)}
for i in range(3):
    trajectory.append(step(i))
    if i in [0,1]:snapshots[i+1]=tm.checkpoint(m,opt,i+1,data_id,context)
replays=[]
for saved_step in [1,2]:
    tm.restore(snapshots[saved_step],m,opt,data_id,context);actual=[step(i) for i in range(saved_step,3)];assert actual==trajectory[saved_step:];replays.append({'resume_after_update':saved_step,'replayed':actual,'exact_equal':True})
    assert all(x['step'].item()==saved_step for x in snapshots[saved_step]['optimizer']['state'].values())
ok('dropout-optimizer-RNG-resume',replays=replays)
negative=[]
def reject(name,mutate):
    obj=copy.deepcopy(snapshots[1]);mutate(obj);before=tm.state_sha(m)
    try:tm.restore(obj,m,opt,data_id,context)
    except (ValueError,TypeError,KeyError) as exc:assert tm.state_sha(m)==before;negative.append({'case':name,'rejected':True,'error':str(exc)});return
    raise AssertionError('Invalid checkpoint accepted: '+name)
reject('bool-schema',lambda x:x.update(schema=True));reject('bool-step',lambda x:x.update(step=True));reject('wrong-data',lambda x:x.update(data_id='0'*64));reject('wrong-config',lambda x:x['config'].update(hidden=65));reject('missing-weight',lambda x:x['weights'].pop(next(iter(x['weights']))));reject('nonfinite-weight',lambda x:next(iter(x['weights'].values())).view(-1).__setitem__(0,float('nan')));reject('wrong-LR',lambda x:x['optimizer']['param_groups'][0].update(lr=.1));reject('bad-RNG',lambda x:x.update(rng=x['rng'].float()));reject('wrong-slot-shape',lambda x:x['optimizer']['state'][0].update(exp_avg=torch.zeros(1)))
reject('bool-optimizer-id',lambda x:x['optimizer']['param_groups'][0]['params'].__setitem__(0,False));reject('changed-RNG-identity',lambda x:x['rng'].__setitem__(0,int(x['rng'][0])^1))
out=fresh(a.output);save(out/'results.json',{'passed':True,'parameters':sum(x.numel() for x in m.parameters()),'torch':torch.__version__,'dtype':'float64','threads':1,'config':tm.CONFIG,'checks':checks,'checkpoint_negative_cases':negative,'trajectory':trajectory,'calls':dict(tm.COUNTERS),'longest_contiguous_updates':3,'full_training':False,'full_media_generation':False,'GPU_calls':0,'scope':'Original RGB-grid/stereo-event tiny model only; no H3 weights, VAE or actual audio/video synthesis; unequal masks are diagnostic cases, not changed dataset'});print(tm.COUNTERS)
