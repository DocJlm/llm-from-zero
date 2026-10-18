"""Original tiny video flow experiment; explicit commands only, no downloads.

Predict eight future RGB frames from one frame and structured motion. This is
not a pretrained video model, SAT/SVD reproduction, or natural-language model.
"""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import sys
import traceback
import numpy as np
import torch
from torch import nn
import b_build_data_v2 as material

HERE=Path(__file__).resolve().parent
SOURCE=Path(__file__).resolve()


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:
        f.write(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def setup():
    cfg=json.loads((HERE/'b-experiment-v1.json').read_bytes())
    data_cfg=json.loads((HERE/'b-data-inputs-v2.json').read_bytes())
    index=HERE/cfg['dataset']
    if digest(index)!=cfg['dataset_sha256']:raise ValueError('Dataset bytes differ from frozen family-v2 index')
    rows=[json.loads(line) for line in index.read_text(encoding='utf8').splitlines()]
    if len(rows)!=260 or len({r['id'] for r in rows})!=260:raise ValueError('Unexpected dataset identities/count')
    return cfg,data_cfg,rows


def pixel_clip(row, data_cfg):
    frames=[material.frame_bytes(data_cfg,x,y,data_cfg['colors'][row['color']]) for x,y in row['positions']]
    if [hashlib.sha256(b).hexdigest() for b in frames]!=row['frame_sha256']:
        raise ValueError('Rebuilt pixels differ from the original per-frame hashes')
    return np.frombuffer(b''.join(frames),dtype=np.uint8).reshape(9,64,64,3).copy()


def batch(rows, data_cfg, device):
    pixels=np.stack([pixel_clip(r,data_cfg) for r in rows])
    normalized=torch.from_numpy(pixels).permute(0,1,4,2,3).float().div(127.5).sub(1).to(device)
    motion=torch.tensor([[r['direction'],r['speed_pixels_per_frame']/2] for r in rows],dtype=torch.float32,device=device)
    return normalized[:,0],normalized[:,1:],motion


class Block(nn.Module):
    def __init__(self,width,groups,coupled):
        super().__init__()
        self.norm=nn.GroupNorm(groups,width)
        self.spatial=nn.Conv2d(width,width,3,padding=1)
        self.temporal=nn.Conv3d(width,width,(3,1,1),padding=(1,0,0),groups=width,bias=False) if coupled else None
        if self.temporal is not None:nn.init.zeros_(self.temporal.weight)

    def forward(self,x):
        b,t,c,h,w=x.shape
        # GroupNorm observes one frame at a time in both comparison models.
        flat=x.reshape(b*t,c,h,w)
        x=(flat+self.spatial(torch.nn.functional.silu(self.norm(flat)))).reshape(b,t,c,h,w)
        if self.temporal is not None:x=x+self.temporal(x.transpose(1,2)).transpose(1,2)
        return x


class TinyVideoFlow(nn.Module):
    def __init__(self,cfg,coupled):
        super().__init__();self.cfg=dict(cfg);self.coupled=coupled
        width=cfg['hidden'];patch=cfg['patch_size'];nf=cfg['time_frequencies']
        self.patch=nn.Conv2d(6,width,patch,stride=patch)
        self.condition=nn.Sequential(nn.Linear(2*nf+5,2*width),nn.SiLU(),nn.Linear(2*width,width))
        self.blocks=nn.ModuleList([Block(width,cfg['group_norm_groups'],coupled) for _ in range(cfg['blocks'])])
        self.norm=nn.GroupNorm(cfg['group_norm_groups'],width)
        self.output=nn.Conv2d(width,3*patch*patch,1)

    def forward(self,z,tau,first,motion,present):
        b,t,c,h,w=z.shape;p=self.cfg['patch_size'];width=self.cfg['hidden']
        if (t,c,h,w)!=(8,3,64,64):raise ValueError('This frozen model predicts [B,8,3,64,64]')
        context=first*present[:,0,None,None,None]
        x=torch.cat([z,context[:,None].expand(-1,t,-1,-1,-1)],dim=2).reshape(b*t,6,h,w)
        x=self.patch(x).reshape(b,t,width,h//p,w//p)
        freq=torch.arange(1,self.cfg['time_frequencies']+1,device=z.device,dtype=z.dtype)*math.pi
        phase=tau[:,None]*freq[None]
        noise=torch.cat([phase.sin(),phase.cos()],dim=-1)[:,None].expand(-1,t,-1)
        condition_motion=(motion*present[:,1,None])[:,None].expand(-1,t,-1)
        flags=present[:,None].expand(-1,t,-1)
        media=torch.arange(1,t+1,device=z.device,dtype=z.dtype)[None,:,None].expand(b,-1,-1)/t
        cond=torch.cat([noise,condition_motion,flags,media],dim=-1)
        x=x+self.condition(cond)[:,:,:,None,None]
        for block in self.blocks:x=block(x)
        q=self.output(torch.nn.functional.silu(self.norm(x.reshape(b*t,width,h//p,w//p))))
        q=q.reshape(b,t,3,p,p,h//p,w//p).permute(0,1,2,5,3,6,4)
        return q.reshape(b,t,3,h,w)


def make_model(cfg,architecture,seed,device='cpu'):
    if architecture not in ['independent','coupled']:raise ValueError('Unknown architecture')
    torch.manual_seed(seed)
    shared=TinyVideoFlow(cfg,False)
    if architecture=='independent':return shared.to(device)
    model=TinyVideoFlow(cfg,True)
    missing,unexpected=model.load_state_dict(shared.state_dict(),strict=False)
    if unexpected or not all(name.endswith('temporal.weight') for name in missing):
        raise ValueError('Common initialization keys disagree')
    return model.to(device)


def optimizer_for(model,cfg):
    return torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],betas=tuple(cfg['adam_betas']),weight_decay=cfg['weight_decay'])


def train_rows(rows,step,seed,cfg):
    subset=[r for r in rows if r['split']=='train'];n=cfg['global_batch']
    if len(subset)%n:raise ValueError('Frozen training protocol requires exact full batches')
    epoch,offset=divmod(step,len(subset)//n)
    generator=torch.Generator().manual_seed(100000+seed+epoch)
    order=torch.randperm(len(subset),generator=generator).tolist()
    return [subset[i] for i in order[offset*n:(offset+1)*n]]


def update(model,optimizer,rows,data_cfg,cfg,generator,micro_batch,device):
    if len(rows)!=cfg['global_batch'] or micro_batch<1:raise ValueError('Use the frozen effective batch')
    first,target,motion=batch(rows,data_cfg,device);n=len(rows)
    epsilon=torch.randn(target.shape,generator=generator).to(device)
    tau=torch.rand(n,generator=generator).to(device)
    random_flags=torch.rand(n,2,generator=generator)
    drop=torch.tensor([cfg['condition_dropout_frame'],cfg['condition_dropout_motion']])
    present=(random_flags>=drop).float().to(device)
    z=(1-tau[:,None,None,None,None])*epsilon+tau[:,None,None,None,None]*target
    velocity=target-epsilon
    model.train();optimizer.zero_grad(set_to_none=True);loss_value=0.0
    for start in range(0,n,micro_batch):
        stop=min(n,start+micro_batch)
        prediction=model(z[start:stop],tau[start:stop],first[start:stop],motion[start:stop],present[start:stop])
        loss=(prediction-velocity[start:stop]).square().mean()*(stop-start)/n
        if not torch.isfinite(loss):raise FloatingPointError('Nonfinite training loss')
        loss.backward();loss_value+=float(loss.detach())
    norm=torch.nn.utils.clip_grad_norm_(model.parameters(),cfg['gradient_clip'],error_if_nonfinite=True)
    optimizer.step()
    return dict(loss=loss_value,pre_clip_grad_norm=float(norm),samples=n,future_frames=n*8)


def protocol_identity(cfg):
    return dict(config_sha256=digest(HERE/'b-experiment-v1.json'),dataset_sha256=cfg['dataset_sha256'],
                source_sha256=digest(SOURCE),material_source_sha256=digest(HERE/'b_build_data_v2.py'))


def save_state(path,model,optimizer,generator,step,seed,architecture,cfg):
    path=Path(path)
    if path.exists() or path.with_suffix(path.suffix+'.sha256').exists():raise FileExistsError(path)
    payload=dict(version=cfg['version'],protocol=protocol_identity(cfg),model=model.state_dict(),
                 optimizer=optimizer.state_dict(),generator=generator.get_state(),step=step,seed=seed,
                 architecture=architecture,torch_version=str(torch.__version__),device=str(next(model.parameters()).device))
    temp=path.with_suffix(path.suffix+'.tmp')
    with temp.open('xb') as f:torch.save(payload,f)
    os.replace(temp,path)
    with path.with_suffix(path.suffix+'.sha256').open('x',encoding='ascii') as f:f.write(digest(path)+'\n')
    return dict(file=path.name,sha256=digest(path),step=step)


def read_state(path,cfg):
    path=Path(path)
    if digest(path)!=path.with_suffix(path.suffix+'.sha256').read_text(encoding='ascii').strip():
        raise ValueError('Checkpoint SHA256 mismatch')
    state=torch.load(path,map_location='cpu',weights_only=True)
    if state['version']!=cfg['version'] or state['protocol']!=protocol_identity(cfg):raise ValueError('Checkpoint protocol identity mismatch')
    return state


def restore(state,cfg,device):
    model=make_model(cfg,state['architecture'],state['seed'],device);model.load_state_dict(state['model'])
    optimizer=optimizer_for(model,cfg);optimizer.load_state_dict(state['optimizer'])
    generator=torch.Generator();generator.set_state(state['generator'])
    return model,optimizer,generator


@torch.no_grad()
def euler(field,z,first,motion,present,steps):
    if type(steps) is not int or steps<1:raise ValueError('Positive integer steps required')
    for i in range(steps):
        tau=torch.full((len(z),),i/steps,device=z.device,dtype=z.dtype)
        z=z+field(z,tau,first,motion,present)/steps
        if not torch.isfinite(z).all():raise FloatingPointError('Nonfinite Euler state')
    return z


@torch.no_grad()
def generate(model,row,data_cfg,seed,steps,mode='joint',other_motion=None,device='cpu'):
    first,_,motion=batch([row],data_cfg,device)
    present=torch.ones(1,2,device=device)
    if mode=='frame-only':present[:,1]=0
    elif mode=='motion-only':present[:,0]=0
    elif mode=='shuffled':
        if other_motion is None:raise ValueError('Shuffled mode needs a predetermined alternate motion')
        motion=torch.tensor([other_motion],dtype=torch.float32,device=device)
    elif mode!='joint':raise ValueError('Unknown condition mode')
    generator=torch.Generator().manual_seed(seed)
    z=torch.randn((1,8,3,64,64),generator=generator).to(device)
    model.eval();future=euler(model,z,first,motion,present,steps)
    out_of_range=float((future.abs()>1).float().mean())
    full=torch.cat([first[:,None],future],dim=1)
    pixels=full[0].permute(0,2,3,1).add(1).mul(127.5).round().clamp(0,255).byte().cpu().numpy()
    if not np.array_equal(pixels[0],pixel_clip(row,data_cfg)[0]):raise AssertionError('Known first frame changed')
    return pixels,dict(out_of_range_fraction=out_of_range,steps=steps,condition_mode=mode)


def measure(pixels,row,data_cfg):
    if pixels.shape!=(9,64,64,3) or pixels.dtype!=np.uint8:raise ValueError('Expected uint8 [9,64,64,3]')
    truth=pixel_clip(row,data_cfg);palette=np.array(data_cfg['colors'][row['color']],dtype=np.int16)
    positions=[];frames=[]
    for frame in pixels[1:]:
        mask=np.max(np.abs(frame.astype(np.int16)-palette),axis=-1)<=24
        ys,xs=np.where(mask);area=len(xs)
        box=None if not area else [int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]
        valid=bool(30<=area<=90 and box is not None and 6<=box[2]-box[0]<=10 and 6<=box[3]-box[1]<=10)
        positions.append(box[:2] if valid else None)
        frames.append(dict(area=area,box=box,valid=valid,reason=None if valid else 'palette_area_or_box_outside_protocol'))
    errors=[(abs(p[0]-target[0]),abs(p[1]-target[1])) for p,target in zip(positions,row['positions'][1:]) if p is not None]
    complete=len(errors)==8
    velocity=None
    if complete:
        j=np.arange(9,dtype=float);x=np.array([row['positions'][0][0]]+[p[0] for p in positions],dtype=float)
        velocity=float(np.sum((j-j.mean())*(x-x.mean()))/np.sum((j-j.mean())**2))
    difference=pixels[1:].astype(np.float64)-truth[1:].astype(np.float64)
    mse=float(np.mean(difference**2))
    foreground=np.any(truth[1:]!=np.array(data_cfg['background'],dtype=np.uint8),axis=-1)
    return dict(valid_future_frames=len(errors),future_frames=8,frame_details=frames,
        horizontal_error_sum=sum(e[0] for e in errors),vertical_error_sum=sum(e[1] for e in errors),
        horizontal_mae=None if not errors else sum(e[0] for e in errors)/len(errors),
        complete_detection=complete,task_success=bool(complete and all(max(e)<=2 for e in errors)),
        direction_correct=bool(velocity is not None and velocity*row['direction']>.25),velocity=velocity,
        velocity_error=None if velocity is None else abs(velocity-row['direction']*row['speed_pixels_per_frame']),
        endpoint_error=None if positions[-1] is None else abs(positions[-1][0]-row['positions'][-1][0]),
        first_frame_exact=bool(np.array_equal(pixels[0],truth[0])),future_pixel_mse=mse,
        future_psnr='Infinity' if mse==0 else 10*math.log10(255**2/mse),
        foreground_pixel_mse=float(np.mean(difference[foreground]**2)))


def summarize(records):
    accepted=[r['metrics'] for r in records if r['status']=='ok'];den=len(records)
    valid=sum(r['valid_future_frames'] for r in accepted)
    return dict(requested=den,evaluated=len(accepted),failed=den-len(accepted),
                valid_future_frames=valid,requested_future_frames=den*8,
                valid_frame_coverage=valid/(den*8) if den else None,
                success_rate=sum(r['task_success'] for r in accepted)/den if den else None,
                direction_success_rate=sum(r['direction_correct'] for r in accepted)/den if den else None,
                conditional_horizontal_mae=sum(r['horizontal_error_sum'] for r in accepted)/valid if valid else None,
                complete_detection_rate=sum(r['complete_detection'] for r in accepted)/den if den else None)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='command',required=True)
    train=sub.add_parser('train');train.add_argument('--architecture',choices=['independent','coupled'],required=True)
    train.add_argument('--seed',type=int,required=True);train.add_argument('--updates',type=int,default=2000)
    train.add_argument('--micro-batch',type=int,default=2);train.add_argument('--resume',type=Path)
    sample=sub.add_parser('sample');sample.add_argument('--checkpoint',type=Path,required=True)
    sample.add_argument('--split',choices=['validation','test','test_speed_ood'],required=True)
    sample.add_argument('--mode',choices=['joint','frame-only','motion-only','shuffled'],default='joint')
    sample.add_argument('--seeds',type=int,nargs='+',default=[101,103,107,109])
    evaluate=sub.add_parser('evaluate');evaluate.add_argument('--samples',type=Path,required=True)
    controls=sub.add_parser('controls');controls.add_argument('--split',choices=['validation','test','test_speed_ood'],required=True)
    for parser in [train,sample,evaluate,controls]:
        parser.add_argument('--output',type=Path,required=True);parser.add_argument('--device',default='cpu')
    args=ap.parse_args();out=args.output.resolve()
    if out.exists():ap.error('Output must be a new directory')
    if args.device!='cpu' and not (args.device.startswith('cuda') and torch.cuda.is_available()):ap.error('Unavailable explicit device')
    cfg,data_cfg,rows=setup();out.mkdir(parents=True);torch.set_num_threads(1)
    run=dict(started_at=datetime.now(timezone.utc).isoformat(),command=sys.argv,status='running',
             protocol=protocol_identity(cfg),runtime=dict(python=sys.version,torch=str(torch.__version__),numpy=np.__version__,device=args.device,threads=1),
             optimizer_updates_this_run=0,pretrained_weights=False)
    try:
        if args.command=='train':
            if not 0<args.updates<=cfg['updates']:raise ValueError('Updates must be within frozen total budget')
            if args.seed not in cfg['train_seeds']:raise ValueError('Use a frozen training seed')
            if args.resume:
                state=read_state(args.resume,cfg)
                if (state['architecture'],state['seed'])!=(args.architecture,args.seed):raise ValueError('Resume identity differs')
                if state['device']!=args.device or state['torch_version']!=str(torch.__version__):raise ValueError('Resume requires the same device and torch version')
                model,optimizer,generator=restore(state,cfg,args.device);start=state['step']
                run['parent_checkpoint']=dict(path=str(args.resume.resolve()),sha256=digest(args.resume))
            else:
                model=make_model(cfg,args.architecture,args.seed,args.device);optimizer=optimizer_for(model,cfg)
                generator=torch.Generator().manual_seed(200000+args.seed);start=0
            if start>=args.updates:raise ValueError('No remaining updates; preserve the existing checkpoint')
            run['parameters']=sum(p.numel() for p in model.parameters());run['checkpoints']=[]
            with (out/'losses.jsonl').open('x',encoding='utf8') as log:
                for step in range(start,args.updates):
                    selected=train_rows(rows,step,args.seed,cfg)
                    values=update(model,optimizer,selected,data_cfg,cfg,generator,args.micro_batch,args.device)
                    log.write(json.dumps(dict(step=step+1,sample_ids=[r['id'] for r in selected],**values),allow_nan=False)+'\n');log.flush()
                    run['optimizer_updates_this_run']+=1
                    if (step+1)%cfg['checkpoint_every']==0 or step+1==args.updates:
                        run['checkpoints'].append(save_state(out/f'step-{step+1:06d}.pt',model,optimizer,generator,step+1,args.seed,args.architecture,cfg))
        elif args.command=='sample':
            if len(set(args.seeds))!=len(args.seeds):raise ValueError('Duplicate evaluation seeds')
            state=read_state(args.checkpoint,cfg);model=make_model(cfg,state['architecture'],state['seed'],args.device)
            model.load_state_dict(state['model']);subset=[r for r in rows if r['split']==args.split];records=[]
            for i,row in enumerate(subset):
                alternate=subset[(i+1)%len(subset)]
                alternate_motion=[alternate['direction'],alternate['speed_pixels_per_frame']/2]
                for seed in args.seeds:
                    rec=dict(id=row['id'],seed=seed,family_id=row['family_id'],group_id=row['group_id'],status='failed')
                    try:
                        pixels,extra=generate(model,row,data_cfg,seed,cfg['sample_steps'],args.mode,alternate_motion,args.device)
                        path=out/f"{row['id']}__seed{seed}.npy"
                        with path.open('xb') as f:np.save(f,pixels,allow_pickle=False)
                        rec.update(status='ok',file=path.name,sha256=digest(path),**extra)
                    except Exception:rec['error']=traceback.format_exc()
                    records.append(rec)
            write_json(out/'samples.json',dict(protocol=protocol_identity(cfg),checkpoint_sha256=digest(args.checkpoint),
                architecture=state['architecture'],train_seed=state['seed'],checkpoint_step=state['step'],split=args.split,
                mode=args.mode,seeds=args.seeds,records=records))
            run['sample_requests']=len(records);run['sample_failures']=sum(r['status']!='ok' for r in records)
        elif args.command=='evaluate':
            manifest=json.loads((args.samples/'samples.json').read_bytes())
            if manifest['protocol']!=protocol_identity(cfg):raise ValueError('Sample protocol identity mismatch')
            lookup={r['id']:r for r in rows if r['split']==manifest['split']}
            expected={(rid,seed) for rid in lookup for seed in manifest['seeds']}
            pairs=[(r['id'],r['seed']) for r in manifest['records']]
            if len(pairs)!=len(set(pairs)) or set(pairs)!=expected:raise ValueError('Sample request coverage is incomplete or duplicated')
            records=[]
            for item in manifest['records']:
                rec={k:item[k] for k in ['id','seed','group_id','family_id','status']}
                try:
                    if item['status']!='ok':raise ValueError(item.get('error','generation failed'))
                    path=args.samples/item['file']
                    if path.parent.resolve()!=args.samples.resolve() or digest(path)!=item['sha256']:raise ValueError('Output path/hash mismatch')
                    rec['metrics']=measure(np.load(path,allow_pickle=False),lookup[item['id']],data_cfg)
                except Exception:rec.update(status='failed',error=traceback.format_exc())
                records.append(rec)
            groups={g:summarize([r for r in records if r['group_id']==g]) for g in sorted({r['group_id'] for r in records})}
            families={f:summarize([r for r in records if r['family_id']==f]) for f in sorted({r['family_id'] for r in records})}
            write_json(out/'metrics.json',dict(samples_sha256=digest(args.samples/'samples.json'),summary=summarize(records),groups=groups,families=families,records=records))
        else:
            records=[]
            for row in [r for r in rows if r['split']==args.split]:
                truth=pixel_clip(row,data_cfg)
                reverse=np.stack([np.frombuffer(material.frame_bytes(data_cfg,2*row['positions'][0][0]-x,y,data_cfg['colors'][row['color']]),dtype=np.uint8).reshape(64,64,3) for x,y in row['positions']])
                for label,pixels in [('oracle-target',truth),('copy-first',np.repeat(truth[:1],9,axis=0)),('reverse-oracle',reverse)]:
                    records.append(dict(id=row['id'],control=label,status='ok',group_id=row['group_id'],family_id=row['family_id'],metrics=measure(pixels,row,data_cfg)))
            write_json(out/'controls.json',dict(scope='analytic inputs, not learned outputs',records=records,
                summaries={label:summarize([r for r in records if r['control']==label]) for label in ['oracle-target','copy-first','reverse-oracle']}))
        run['status']='complete'
    except Exception:
        run['status']='failed';run['error']=traceback.format_exc()
    run['finished_at']=datetime.now(timezone.utc).isoformat();write_json(out/'run.json',run)
    print(json.dumps(dict(output=str(out),status=run['status'],optimizer_updates=run['optimizer_updates_this_run'])))
    if run['status']!='complete':raise SystemExit(1)


if __name__=='__main__':main()
