"""DDP-correct global masked means, including uneven valid-point counts."""
import torch
import torch.distributed as dist
from torch.nn import functional as F

def denominators(target,variant):
    surface=target['surface'].sum();n=target['star'].numel()
    values={'albedo':surface*3,'mr':surface*2,'star':surface,'consistency':surface*6}
    if variant=='independent_views':values.update(mask=n,depth=surface)
    else:values.update(sdf=n,inside=target['occupancy_valid'].sum())
    keys=sorted(values);device=target['star'].device
    tensor=torch.stack([torch.as_tensor(values[k],device=device,dtype=torch.float64) for k in keys])
    if dist.is_initialized():dist.all_reduce(tensor)
    if torch.any(tensor<=0):raise ValueError('Empty supervision term')
    return dict(zip(keys,tensor))

def objective(first,second,target,variant,counts,world):
    surface=target['surface']
    def total(pred):
        terms={'albedo':F.mse_loss(pred['material'][...,:3].float()[surface],target['material'][...,:3][surface],reduction='sum'),
          'mr':F.mse_loss(pred['material'][...,3:].float()[surface],target['material'][...,3:][surface],reduction='sum'),
          'star':F.binary_cross_entropy_with_logits(pred['star'].float()[surface],target['star'][surface],reduction='sum')}
        if variant=='independent_views':
            terms['mask']=F.binary_cross_entropy_with_logits(pred['mask'].float(),target['mask'],reduction='sum')
            terms['depth']=F.huber_loss(pred['depth'].float()[surface],target['depth'][surface],delta=.03,reduction='sum')
        else:
            terms['sdf']=F.huber_loss(pred['sdf'].float(),target['sdf'],delta=.1,reduction='sum');valid=target['occupancy_valid']
            terms['inside']=F.binary_cross_entropy_with_logits(-pred['sdf'].float()[valid]/.2,target['inside'][valid],reduction='sum')
        return terms
    a,b=total(first),total(second);terms={k:(a[k]+b[k])*.5*world/counts[k].to(a[k].dtype) for k in a}
    pa=torch.cat([first['material'].float(),first['star'].float().sigmoid()[...,None]],-1)[surface]
    pb=torch.cat([second['material'].float(),second['star'].float().sigmoid()[...,None]],-1)[surface]
    terms['consistency']=F.mse_loss(pa,pb,reduction='sum')*world/counts['consistency'].to(pa.dtype)
    core=terms['mask']+terms['depth'] if variant=='independent_views' else terms['sdf']+.2*terms['inside']
    loss=core+.5*terms['albedo']+.5*terms['mr']+terms['star']+(0 if variant=='no_consistency' else .1)*terms['consistency']
    return loss,{**terms,'loss':loss}
