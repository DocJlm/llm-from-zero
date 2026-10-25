"""Bounded CPU diagnostics and exact checkpoint recovery; full-run gate is explicit."""
import io
import json
import hashlib
import random
import time
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from . import model
from .data import verify
from .inputs import load_conditions
from .geometry import training_queries
from .io import load_json,write_json,atomic_bytes,digest,source_signature

class Stream:
    def __init__(self,n,rng):self.n=n;self.rng=rng;self.order=[];self.position=0
    def next(self,batch):
        result=[]
        for _ in range(batch):
            if self.position==len(self.order):self.order=self.rng.permutation(self.n).tolist();self.position=0
            result.append(self.order[self.position]);self.position+=1
        return result
    def state(self):return {'order':self.order,'position':self.position,'n':self.n}
    def restore(self,state):
        if state['n']!=self.n:raise ValueError('Sampler length changed')
        self.order=state['order'];self.position=state['position']

def view_queries(root,oid,q,rng):
    pieces=[]
    for az in rng.choice(np.arange(0,360,60),2,replace=False):
        with np.load(root/'truth'/oid/f'view-{az}.npz',allow_pickle=False) as f:
            mask=f['mask'].ravel();fg=np.flatnonzero(mask);bg=np.flatnonzero(~mask)
            indices=np.concatenate([rng.choice(fg,q//4),rng.choice(bg,q//4)])
            y,x=np.divmod(indices,64);pixels=np.stack([(x+.5)/64*2-1,(y+.5)/64*2-1],-1).astype('float32')
            pieces.append({'pixels':pixels,'target_camera':np.broadcast_to(f['camera'][:3].reshape(1,12),(len(indices),12)).copy(),
              'surface':mask[indices],'mask':mask[indices].astype('float32'),
              'depth':np.nan_to_num(f['depth'].ravel()[indices],nan=3.),
              'material':f['material'].reshape(-1,5)[indices],'star':f['star'].ravel()[indices].astype('float32')})
    return {k:np.concatenate([p[k] for p in pieces]) for k in pieces[0]}

def supervised(pred,target,variant):
    mask=target['surface']
    terms={'albedo':F.mse_loss(pred['material'][...,:3][mask],target['material'][...,:3][mask]),
           'mr':F.mse_loss(pred['material'][...,3:][mask],target['material'][...,3:][mask]),
           'star':F.binary_cross_entropy_with_logits(pred['star'][mask],target['star'][mask])}
    if variant=='independent_views':
        terms['mask']=F.binary_cross_entropy_with_logits(pred['mask'],target['mask'])
        terms['depth']=F.huber_loss(pred['depth'][mask],target['depth'][mask],delta=.03)
        core=terms['mask']+terms['depth']
    else:
        terms['sdf']=F.huber_loss(pred['sdf'],target['sdf'],delta=.1)
        valid=target['occupancy_valid']
        terms['inside']=F.binary_cross_entropy_with_logits(-pred['sdf'][valid]/.2,target['inside'][valid])
        core=terms['sdf']+.2*terms['inside']
    return core+.5*terms['albedo']+.5*terms['mr']+terms['star'],terms

def objective(first,second,target,variant):
    a,ta=supervised(first,target,variant);b,tb=supervised(second,target,variant);mask=target['surface']
    pa=torch.cat([first['material'],first['star'].sigmoid()[...,None]],-1)[mask]
    pb=torch.cat([second['material'],second['star'].sigmoid()[...,None]],-1)[mask]
    cons=F.mse_loss(pa,pb);weight=0 if variant=='no_consistency' else .1
    total=(a+b)/2+weight*cons
    terms={k:float(((ta[k]+tb[k])/2).detach()) for k in ta};terms['consistency']=float(cons.detach());terms['loss']=float(total.detach())
    return total,terms

def save_checkpoint(path,network,opt,scheduler,step,config,manifest_hash,rng,stream):
    ng=np.random.get_state()
    state={'format':1,'model':network.state_dict(),'optimizer':opt.state_dict(),'scheduler':scheduler.state_dict(),
        'step':step,'config':config,'manifest_hash':manifest_hash,'source_signature':source_signature(),
        'rng':{'torch':torch.get_rng_state(),'python':random.getstate(),'generator':rng.bit_generator.state,
               'numpy_legacy':(ng[0],ng[1].tolist(),ng[2],ng[3],ng[4])},
        'sampler':stream.state(),'amp':None,'cuda_rng':[],'world_size':1,'torch_version':str(torch.__version__)}
    buf=io.BytesIO();torch.save(state,buf);atomic_bytes(path,buf.getvalue());atomic_bytes(str(path)+'.sha256',(digest(path)+'\n').encode())

def checked_checkpoint(path):
    path=Path(path)
    if digest(path)!=Path(str(path)+'.sha256').read_text().strip():raise ValueError('Checkpoint hash mismatch')
    return torch.load(path,map_location='cpu',weights_only=True)

def run(root,config_path,output,resume=None,stop_after=None):
    root=Path(root);out=Path(output);config=load_json(config_path)
    if config['profile']!='diagnostic':raise NotImplementedError('Full-run validation/asset checkpoint selection gate not yet implemented')
    if config['updates']>12 or config['batch']!=2 or config['queries']!=64:raise ValueError('Diagnostic resource limit')
    if out.exists():raise FileExistsError(out)
    start=time.perf_counter();manifest=verify(root);mh=digest(root/'manifest.json')
    if manifest['profile']!='diagnostic':raise ValueError('Diagnostic must use diagnostic data')
    rows=[x for x in load_json(root/'truth/objects.json')['objects'] if x['split']=='train']
    if len(rows)!=8:raise ValueError('Unexpected training split')
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    seed=config['seed'];torch.manual_seed(seed);random.seed(seed);np.random.seed(seed);rng=np.random.default_rng(seed)
    net=model.create(config['variant']);opt=torch.optim.AdamW(net.parameters(),lr=config['lr'],weight_decay=.01)
    def factor(i):
        if i<config['warmup']:return (i+1)/config['warmup']
        ratio=min(1,(i-config['warmup'])/max(1,config['updates']-config['warmup']))
        return float(.1+.9*(1+np.cos(np.pi*ratio))/2)
    scheduler=torch.optim.lr_scheduler.LambdaLR(opt,factor);stream=Stream(len(rows),rng);begin=0
    if resume:
        state=checked_checkpoint(resume)
        if state['config']!=config or state['manifest_hash']!=mh or state['source_signature']!=source_signature():raise ValueError('Resume identity mismatch')
        net.load_state_dict(state['model']);opt.load_state_dict(state['optimizer']);scheduler.load_state_dict(state['scheduler']);begin=state['step']
        torch.set_rng_state(state['rng']['torch']);random.setstate(state['rng']['python']);rng.bit_generator.state=state['rng']['generator']
        ng=state['rng']['numpy_legacy'];np.random.set_state((ng[0],np.array(ng[1],dtype='uint32'),ng[2],ng[3],ng[4]));stream.restore(state['sampler'])
    end=config['updates'] if stop_after is None else stop_after
    if not begin<end<=config['updates']:raise ValueError('Invalid stop step')
    out.mkdir(parents=True);write_json(out/'config.json',config)
    cache={row['object_id']:[load_conditions(root/'public'/row['object_id']/f'L{k}') for k in range(2)] for row in rows}
    with (out/'steps.jsonl').open('x',encoding='utf8') as log:
        for step in range(begin,end):
            ids=stream.next(config['batch']);selected=[rows[i] for i in ids];targets=[]
            for row in selected:
                targets.append(view_queries(root,row['object_id'],config['queries'],rng) if config['variant']=='independent_views' else training_queries(row['parameters'],config['queries'],rng))
            target={k:torch.from_numpy(np.stack([t[k] for t in targets])) for k in targets[0]}
            fingerprints=hashlib.sha256(b''.join(v.numpy().tobytes() for _,v in sorted(target.items()))).hexdigest()
            outputs=[]
            for li in range(2):
                ims=torch.from_numpy(np.stack([cache[r['object_id']][li][0] for r in selected]));poses=torch.from_numpy(np.stack([cache[r['object_id']][li][1] for r in selected]))
                outputs.append(net(ims,poses,target['pixels'],target['target_camera']) if config['variant']=='independent_views' else net(ims,poses,target['xyz']))
            loss,terms=objective(*outputs,target,config['variant'])
            if not torch.isfinite(loss):raise FloatingPointError('Nonfinite loss')
            opt.zero_grad(set_to_none=True);loss.backward();norm=torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            if not torch.isfinite(norm):raise FloatingPointError('Nonfinite gradient')
            lr=opt.param_groups[0]['lr'];opt.step();scheduler.step()
            row={'step':step+1,'objects':[r['object_id'] for r in selected],'query_sha256':fingerprints,'lr':lr,'grad_norm':float(norm),'terms':terms}
            log.write(json.dumps(row,allow_nan=False)+'\n');log.flush()
            print(f'{config["variant"]} step {step+1}/{config["updates"]} loss={terms["loss"]:.6f}',flush=True)
            if step+1 in [5,end]:save_checkpoint(out/f'step-{step+1:06}.pt',net,opt,scheduler,step+1,config,mh,rng,stream)
    result={'status':'diagnostic_completed','variant':config['variant'],'global_step':end,'updates_this_process':end-begin,
      'neural_top_level_forwards':2*(end-begin),'autograd_calls':end-begin,'optimizer_updates':end-begin,'full_training':False,
      'parameters':sum(p.numel() for p in net.parameters()),'seconds':time.perf_counter()-start,
      'checkpoint':f'step-{end:06}.pt','checkpoint_sha256':digest(out/f'step-{end:06}.pt'),
      'manifest_hash':mh,'source_signature':source_signature(),'generalization_or_asset_quality_verified':False}
    write_json(out/'result.json',result);return result
