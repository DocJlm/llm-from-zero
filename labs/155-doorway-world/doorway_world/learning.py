import copy
import hashlib
import io
import math
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from .io import digest,json_bytes,atomic,read_json,write_json,signature
from .cameras import LOW,HIGH,features,pixel_features
from .inputs import load
from .model import create

def inference_signature():
    folder=Path(__file__).parent
    return hashlib.sha256(json_bytes({n:digest(folder/n) for n in ['model.py','inputs.py','cameras.py','io.py']})).hexdigest()
def tensor_digest(state):
    h=hashlib.sha256()
    for k,v in sorted(state.items()):
        a=v.detach().cpu().contiguous().numpy();h.update(k.encode());h.update(str(a.dtype).encode());h.update(str(a.shape).encode());h.update(a.tobytes())
    return h.hexdigest()
def save_torch(path,value):
    b=io.BytesIO();torch.save(value,b);atomic(path,b.getvalue());atomic(str(path)+'.sha256',(digest(path)+'\n').encode())
def load_torch(path):
    if Path(str(path)+'.sha256').read_text('ascii').strip()!=digest(path):raise ValueError('Checkpoint checksum mismatch')
    return torch.load(path,map_location='cpu',weights_only=True)
def config(profile,kind,seed):
    if profile not in {'diagnostic','cpu-v1','gpu-scaled-v1'} or kind not in {'M','S','V'} or type(seed) is not int:raise ValueError('Config')
    return {'format':'doorway-training-v1','profile':profile,'model':kind,'seed':seed,
            'steps':{'diagnostic':12,'cpu-v1':4000,'gpu-scaled-v1':20000}[profile],
            'global_worlds':{'diagnostic':4,'cpu-v1':16,'gpu-scaled-v1':64}[profile],
            'micro_worlds':2,'validation_every':100,'warmup':100,'lr':3e-4,'final_lr':3e-5,
            'optimizer':{'betas':[.9,.999],'eps':1e-8,'weight_decay':.01},'clip_norm':1.,'precision':'fp32'}
def lr_for(update,cfg):
    if not 1<=update<=cfg['steps']:raise ValueError('Update out of budget')
    if update<=cfg['warmup']:return cfg['lr']*update/cfg['warmup']
    f=(update-cfg['warmup'])/(cfg['steps']-cfg['warmup'])
    return cfg['final_lr']+(cfg['lr']-cfg['final_lr'])*.5*(1+math.cos(math.pi*f))
def objective(kind,pred,targets):
    if kind!='V':
        mse=(pred['unit_parameters']-targets['unit_parameters']).square().mean(-1)
        bce=F.binary_cross_entropy_with_logits(pred['branch_logit'],targets['branch'],reduction='none')
        return mse+bce,{'parameter_MSE':mse,'branch_BCE':bce}
    mask=targets['valid'].float();den=mask.sum(-1).clamp_min(1)
    rgb=((pred['rgb']-targets['rgb']).abs().mean(-1)*mask).sum(-1)/den
    depth=((pred['depth']-targets['depth']).abs()*mask).sum(-1)/den
    hit=F.binary_cross_entropy_with_logits(pred['hit_logit'],mask,reduction='none').mean(-1)
    return rgb+.02*depth+hit,{'rgb_MAE':rgb,'depth_MAE':depth,'hit_BCE':hit}
def batches(root,index,rows,modes,rng=None,fixed=None):
    conditions=[]
    for row,mode in zip(rows,modes):
        c=load(root/row['single' if mode==1 else 'dual'])
        if rng is not None and mode==2 and rng.integers(2):
            c={**c,'images':c['images'][::-1].copy(),'cameras':c['cameras'][::-1].copy(),'ids':c['ids'][::-1]}
        conditions.append(c)
    targets={'unit_parameters':torch.tensor((np.asarray([r['parameters'] for r in rows])-LOW)/(HIGH-LOW),dtype=torch.float32),
             'branch':torch.tensor([r['branch'] for r in rows],dtype=torch.float32)}
    if fixed is None and rng is None:return conditions,targets,None,None,None
    choices=[];pix=[];rgbs=[];depths=[];valid=[];cams=[]
    for row in rows:
        if fixed is None:
            c=int(rng.integers(12));pixels=rng.choice(96*64,512,replace=False)
        else:c,pixels=fixed[row['group']]
        target_id=2+c
        with np.load(root/row['target'],allow_pickle=False) as z:
            rgbs.append(z['linear_rgb'][target_id].reshape(-1,3)[pixels]);depths.append(z['depth'][target_id].ravel()[pixels]);valid.append(z['valid'][target_id].ravel()[pixels])
        cams.append(features(index['K'],index['c2w'][target_id]));pix.append(pixel_features(pixels))
        choices.append({'world':row['world'],'camera':index['camera_ids'][target_id],'pixels':list(map(int,pixels))})
    targets.update(rgb=torch.tensor(np.stack(rgbs)),depth=torch.tensor(np.stack(depths)),valid=torch.tensor(np.stack(valid)))
    return conditions,targets,torch.tensor(np.stack(cams)),torch.tensor(np.stack(pix)),choices
def fixed_validation(index):
    rng=np.random.Generator(np.random.PCG64(20261030));groups=sorted({r['group'] for r in index['worlds'] if r['split']=='validation'})
    return {g:(int(rng.integers(12)),rng.choice(96*64,512,replace=False)) for g in groups}
def validate(net,root,index,cfg,counts,device):
    rows=[r for r in index['worlds'] if r['split']=='validation'];fixed=fixed_validation(index)
    values=[];net.eval()
    with torch.no_grad():
        for mode in ([1] if cfg['model']=='S' else [1,2]):
            for i in range(0,len(rows),2):
                part=rows[i:i+2]
                cond,target,cam,pix,_=batches(root,index,part,[mode]*len(part),fixed=fixed if cfg['model']=='V' else None)
                target={k:v.to(device) for k,v in target.items()}
                pred=net(cond,cam.to(device),pix.to(device)) if cfg['model']=='V' else net(cond)
                loss,_=objective(cfg['model'],pred,target);values.extend(loss.cpu().tolist())
                counts['validation_forwards']+=1;counts['validation_images']+=sum(len(c['images']) for c in cond)
    net.train();return float(np.mean(values))
def train(data,out,cfg,resume=None,stop_after=None,device='cpu'):
    from .data import verify
    root=Path(data);out=Path(out)
    if out.exists():raise FileExistsError(out)
    if cfg!=config(cfg['profile'],cfg['model'],cfg['seed']):raise ValueError('Training config altered')
    manifest=verify(root)
    if manifest['profile']!=cfg['profile']:raise ValueError('Data/profile mismatch')
    dev=torch.device(device)
    if dev.type not in {'cpu','cuda'}:raise ValueError('Device')
    if dev.type=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True);torch.backends.cudnn.benchmark=False
    torch.manual_seed(cfg['seed']);rng=np.random.Generator(np.random.PCG64(cfg['seed']))
    net=create(cfg['model']).to(dev);op=cfg['optimizer']
    optimizer=torch.optim.AdamW(net.parameters(),lr=cfg['lr'],betas=tuple(op['betas']),eps=op['eps'],weight_decay=op['weight_decay'])
    index=read_json(root/'truth/index.json');groups={}
    for row in index['worlds']:
        if row['split']=='train':groups.setdefault(row['group'],[]).append(row)
    keys=sorted(groups)
    if any(len(v)!=2 or sorted(x['branch'] for x in v)!=[0,1] for v in groups.values()):raise ValueError('Incomplete training pairs')
    manifest_hash=digest(root/'manifest.json');source=signature();step=0;history=[];best=None;best_state=None
    counts={k:0 for k in ['training_forwards','training_images','autograd_calls','optimizer_updates','validation_forwards','validation_images']}
    if resume:
        s=load_torch(resume)
        if s['format']!='doorway-checkpoint-v1' or s['config']!=cfg or s['source']!=source or s['manifest_sha256']!=manifest_hash or s['device']!=str(dev):raise ValueError('Resume contract mismatch')
        net.load_state_dict(s['model']);optimizer.load_state_dict(s['optimizer']);step=s['step'];history=s['history'];best=s['best'];best_state=s['best_model'];counts=s['counts']
        rng.bit_generator.state=s['numpy_rng'];torch.set_rng_state(s['torch_rng'])
        if dev.type=='cuda':torch.cuda.set_rng_state(s['cuda_rng'],dev)
        if s['scheduler']!={'updates':step,'next_lr':lr_for(step+1,cfg) if step<cfg['steps'] else None}:raise ValueError('Scheduler cursor mismatch')
    end=cfg['steps'] if stop_after is None else stop_after
    if type(end) is not int or not step<end<=cfg['steps']:raise ValueError('Stop step outside budget')
    out.mkdir(parents=True);write_json(out/'config.json',cfg)
    if best is None:
        score=validate(net,root,index,cfg,counts,dev);best={'step':0,'score':score}
        best_state={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
    start=step
    for step in range(start+1,end+1):
        count=cfg['global_worlds']//2
        chosen=rng.choice(keys,count,replace=False).tolist()
        modes=[1]*count if cfg['model']=='S' else [1]*(count//2)+[2]*(count//2)
        rng.shuffle(modes);optimizer.zero_grad(set_to_none=True);logs=[];loss_sum=0.
        lr=lr_for(step,cfg)
        for group in optimizer.param_groups:group['lr']=lr
        for key,mode in zip(chosen,modes):
            pair=groups[key]
            if cfg['model']=='V':cond,target,cam,pix,choices=batches(root,index,pair,[mode,mode],rng=rng)
            else:
                # Order coins apply without drawing unnecessary target pixels.
                cond,target,cam,pix,choices=batches(root,index,pair,[mode,mode])
                for c in cond:
                    if mode==2 and rng.integers(2):c['images']=c['images'][::-1].copy();c['cameras']=c['cameras'][::-1].copy();c['ids']=c['ids'][::-1]
            target={k:v.to(dev) for k,v in target.items()}
            pred=net(cond,cam.to(dev),pix.to(dev)) if cfg['model']=='V' else net(cond)
            loss,_=objective(cfg['model'],pred,target)
            if not torch.isfinite(loss).all():raise FloatingPointError('Nonfinite objective')
            (loss.sum()/cfg['global_worlds']).backward();loss_sum+=float(loss.detach().sum())
            counts['training_forwards']+=1;counts['training_images']+=sum(len(c['images']) for c in cond);counts['autograd_calls']+=1
            logs.append({'group':key,'mode':mode,'input_hashes':[c['input_hash'] for c in cond],'view_order':[c['ids'] for c in cond],
                         'targets':choices})
        norm=torch.nn.utils.clip_grad_norm_(net.parameters(),cfg['clip_norm'],error_if_nonfinite=True)
        optimizer.step();counts['optimizer_updates']+=1
        row={'step':step,'lr':lr,'loss':loss_sum/cfg['global_worlds'],'gradient_norm':float(norm),'schedule':logs}
        if step%cfg['validation_every']==0 or step==cfg['steps']:
            score=validate(net,root,index,cfg,counts,dev);row['validation']=score
            if score<best['score']-1e-9:
                best={'step':step,'score':score};best_state={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
        history.append(row)
    state={'format':'doorway-checkpoint-v1','config':cfg,'source':source,'manifest_sha256':manifest_hash,'device':str(dev),
           'model':{k:v.detach().cpu().clone() for k,v in net.state_dict().items()},'optimizer':optimizer.state_dict(),
           'step':end,'scheduler':{'updates':end,'next_lr':lr_for(end+1,cfg) if end<cfg['steps'] else None},
           'numpy_rng':rng.bit_generator.state,'torch_rng':torch.get_rng_state(),
           'cuda_rng':torch.cuda.get_rng_state(dev) if dev.type=='cuda' else None,'best':best,'best_model':best_state,'history':history,'counts':counts}
    checkpoint=out/'local-checkpoints'/f'step-{end:06d}.pt';save_torch(checkpoint,state)
    # Export only inference fields, without training data, RNG, targets or optimizer.
    weights={'format':'doorway-weights-v1','model_kind':cfg['model'],'state':best_state,'source':inference_signature(),
             'selected_step':best['step'],'seed':cfg['seed']}
    save_torch(out/'best-model.pt',weights)
    write_json(out/'history.json',history)
    result={'status':('diagnostic_complete' if cfg['profile']=='diagnostic' else 'budget_complete') if end==cfg['steps'] else 'interrupted',
            'model':cfg['model'],'profile':cfg['profile'],'step':end,'full_learning_budget_completed':cfg['profile']!='diagnostic' and end==cfg['steps'],
            'source':source,'manifest_sha256':manifest_hash,'parameter_count':sum(p.numel() for p in net.parameters()),
            'best':best,'counts_cumulative':counts,'updates_this_process':end-start,'checkpoint':str(checkpoint),
            'checkpoint_sha256':digest(checkpoint),'final_model_tensor_sha256':tensor_digest(state['model']),
            'selected_model_tensor_sha256':tensor_digest(best_state),'best_weights_sha256':digest(out/'best-model.pt')}
    write_json(out/'result.json',result);return result
