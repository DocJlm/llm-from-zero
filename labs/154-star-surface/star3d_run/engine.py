"""Fixed-budget CPU/CUDA/DDP training with real validation and full state recovery."""
import contextlib
import datetime
import hashlib
import json
import os
from pathlib import Path
import random
import tempfile
import time
import numpy as np
import torch
import torch.distributed as dist
import torch.multiprocessing as mp
from torch.nn.parallel import DistributedDataParallel
from star3d.model import create
from star3d.inputs import load_conditions
from star3d.data import verify
from star3d.geometry import training_queries
from star3d.train import Stream,view_queries
from star3d.io import digest,load_json,write_json
from .common import load_torch,save_torch,write_model,signature,parameter_digest
from .config import validate
from .losses import denominators,objective
from .workflow import evaluate
from .report import selection_key

def rng_state(device,stream):
    ng=np.random.get_state()
    return {'torch':torch.get_rng_state(),'python':random.getstate(),'numpy_legacy':(ng[0],ng[1].tolist(),ng[2],ng[3],ng[4]),
            'cuda':torch.cuda.get_rng_state(device) if device.type=='cuda' else None,
            'order_generator':stream.rng.bit_generator.state,'stream':stream.state()}

def restore_rng(state,device,stream):
    torch.set_rng_state(state['torch']);random.setstate(state['python']);ng=state['numpy_legacy']
    np.random.set_state((ng[0],np.array(ng[1],dtype='uint32'),ng[2],ng[3],ng[4]))
    if device.type=='cuda':torch.cuda.set_rng_state(state['cuda'],device)
    stream.rng.bit_generator.state=state['order_generator'];stream.restore(state['stream'])

def _worker(rank,world,init_uri,data,config_path,output,resume,stop_after):
    cfg=validate(load_json(config_path));out=Path(output);data=Path(data);device=torch.device('cpu' if cfg['device']=='cpu' else f'cuda:{rank}')
    if cfg['world_size']!=world:raise ValueError('World size/config mismatch')
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    if device.type=='cuda':
        if not torch.cuda.is_available() or rank>=torch.cuda.device_count():raise RuntimeError('Requested CUDA device unavailable')
        torch.cuda.set_device(device)
        if cfg['precision']=='bf16' and not torch.cuda.is_bf16_supported():raise RuntimeError('Requested BF16 unavailable')
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True);torch.backends.cudnn.benchmark=False
    if world>1:
        backend='gloo' if device.type=='cpu' else 'nccl'
        if backend=='nccl' and not dist.is_nccl_available():raise RuntimeError('Multi-GPU profile requires an NCCL-enabled build')
        dist.init_process_group(backend,init_method=init_uri,rank=rank,world_size=world,
             timeout=datetime.timedelta(seconds=180 if cfg['profile']=='diagnostic' else 21600))
    try:
        manifest=verify(data);mh=digest(data/'manifest.json')
        if manifest['profile']!=cfg['profile']:raise ValueError('Dataset/profile mismatch')
        if rank==0:
            if out.exists():raise FileExistsError(out)
            out.mkdir(parents=True);write_json(out/'config.json',cfg)
        if world>1:dist.barrier()
        torch.manual_seed(cfg['seed']);np.random.seed(cfg['seed']);random.seed(cfg['seed'])
        net=create(cfg['variant']).to(device);wrapper=DistributedDataParallel(net,device_ids=[rank] if device.type=='cuda' else None) if world>1 else net
        opt=torch.optim.AdamW(net.parameters(),lr=cfg['lr'],weight_decay=cfg['weight_decay'])
        def factor(i):
            if i<cfg['warmup']:return (i+1)/cfg['warmup']
            f=min(1,(i-cfg['warmup'])/(cfg['updates']-cfg['warmup']))
            return float(.1+.9*(1+np.cos(np.pi*f))/2)
        scheduler=torch.optim.lr_scheduler.LambdaLR(opt,factor)
        rows=[x for x in load_json(data/'truth/objects.json')['objects'] if x['split']=='train']
        stream=Stream(len(rows),np.random.default_rng(cfg['seed']));begin=0;best=None;best_state=None
        if resume:
            state=load_torch(resume)
            if state['format']!=2 or state['config']!=cfg or state['world_size']!=world or state['manifest_hash']!=mh or state['training_signature']!=signature('training'):raise ValueError('Resume contract mismatch')
            net.load_state_dict(state['model']);opt.load_state_dict(state['optimizer']);scheduler.load_state_dict(state['scheduler']);begin=state['step']
            best=state['best'];best_state=state['best_model'];restore_rng(state['rank_states'][rank],device,stream)
        end=cfg['updates'] if stop_after is None else stop_after
        if type(end) is not int or not begin<end<=cfg['updates']:raise ValueError('Stop step out of budget')
        cache={r['object_id']:[load_conditions(data/'public'/r['object_id']/f'L{k}') for k in range(2)] for r in rows}
        counts={'training_forward_calls':0,'autograd_calls':0,'optimizer_calls':0,'validation_encoder_calls':0,'validation_query_calls':0}
        started=time.perf_counter()
        with (out/f'rank-{rank}-steps.jsonl').open('x',encoding='utf8') as log:
            for step in range(begin,end):
                global_ids=stream.next(cfg['global_batch']);slots=list(range(rank,cfg['global_batch'],world));selected=[rows[global_ids[j]] for j in slots]
                targets=[]
                for slot,row in zip(slots,selected):
                    rng=np.random.default_rng(np.random.SeedSequence([cfg['seed'],step,slot]))
                    targets.append(view_queries(data,row['object_id'],cfg['queries'],rng) if cfg['variant']=='independent_views' else training_queries(row['parameters'],cfg['queries'],rng))
                target={k:torch.from_numpy(np.stack([v[k] for v in targets])).to(device) for k in targets[0]}
                query_sha=hashlib.sha256(b''.join(v.detach().cpu().numpy().tobytes() for _,v in sorted(target.items()))).hexdigest()
                ims=[torch.from_numpy(np.stack([cache[r['object_id']][li][0] for r in selected])).to(device) for li in range(2)]
                poses=[torch.from_numpy(np.stack([cache[r['object_id']][li][1] for r in selected])).to(device) for li in range(2)]
                denom=denominators(target,cfg['variant']);opt.zero_grad(set_to_none=True);totals={};local=len(selected)
                for start in range(0,local,cfg['micro_batch']):
                    stop=min(local,start+cfg['micro_batch']);sub={k:v[start:stop] for k,v in target.items()};size=stop-start
                    sync=contextlib.nullcontext() if world==1 or stop==local else wrapper.no_sync()
                    amp=torch.autocast(device_type='cuda',dtype=torch.bfloat16) if cfg['precision']=='bf16' else contextlib.nullcontext()
                    with sync:
                        with amp:
                            x=torch.cat([ims[0][start:stop],ims[1][start:stop]]);p=torch.cat([poses[0][start:stop],poses[1][start:stop]])
                            if cfg['variant']=='independent_views':pred=wrapper(x,p,torch.cat([sub['pixels']]*2),torch.cat([sub['target_camera']]*2))
                            else:pred=wrapper(x,p,torch.cat([sub['xyz']]*2))
                        first={k:v[:size] for k,v in pred.items()};second={k:v[size:] for k,v in pred.items()}
                        loss,terms=objective(first,second,sub,cfg['variant'],denom,world)
                        if not torch.isfinite(loss):raise FloatingPointError('Nonfinite loss')
                        loss.backward();counts['training_forward_calls']+=1;counts['autograd_calls']+=1
                    for k,v in terms.items():totals[k]=totals.get(k,0.)+float(v.detach())
                norm=torch.nn.utils.clip_grad_norm_(net.parameters(),cfg['gradient_clip'])
                if not torch.isfinite(norm):raise FloatingPointError('Nonfinite gradient')
                lr=opt.param_groups[0]['lr'];opt.step();scheduler.step();counts['optimizer_calls']+=1
                keys=sorted(totals);metric=torch.tensor([totals[k] for k in keys],dtype=torch.float64,device=device)
                if world>1:dist.all_reduce(metric);metric/=world
                totals=dict(zip(keys,metric.cpu().tolist()))
                record={'step':step+1,'rank':rank,'global_object_indices':global_ids,'slots':slots,'query_sha256':query_sha,'lr':lr,'grad_norm':float(norm),'global_terms':totals}
                log.write(json.dumps(record,allow_nan=False)+'\n');log.flush()
                evaluate_now=(step+1)%cfg['validate_every']==0 or step+1==cfg['updates']
                if evaluate_now:
                    saved_rng=rng_state(device,stream);payload=[None]
                    if rank==0:
                        try:
                            weights=out/f'validation-{step+1:06}.pt'
                            write_model(weights,net.state_dict(),cfg['variant'],{'step':step+1,'seed':cfg['seed'],'dataset_manifest_sha256':mh,'training_signature':signature('training')})
                            summary=evaluate(data,weights,out/f'validation-{step+1:06}',split='val',resolution=cfg['resolution'],chunk_size=cfg['chunk_size'],device=str(device))
                            if not summary['complete'] or summary['runtime_errors']:raise RuntimeError('Validation incomplete or runtime error; do not select a checkpoint')
                            counts['validation_encoder_calls']+=summary['counts_this_process']['encoder_calls'];counts['validation_query_calls']+=summary['counts_this_process']['query_calls']
                            if best is None or selection_key(summary,step+1)>selection_key(best['summary'],best['step']):
                                best={'step':step+1,'summary':summary,'parameter_sha256':parameter_digest(net.state_dict())}
                                best_state={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
                            payload[0]={'best':best,'error':None}
                        except Exception as exc:payload[0]={'error':str(exc)}
                    if world>1:dist.broadcast_object_list(payload,src=0)
                    restore_rng(saved_rng,device,stream)
                    if payload[0]['error'] is not None:raise RuntimeError(payload[0]['error'])
                    best=payload[0]['best']
                if evaluate_now or step+1==end:
                    local_state=rng_state(device,stream);rank_states=[None]*world
                    if world>1:dist.all_gather_object(rank_states,local_state)
                    else:rank_states=[local_state]
                    if rank==0:
                        state={'format':2,'model':{k:v.detach().cpu() for k,v in net.state_dict().items()},'optimizer':opt.state_dict(),'scheduler':scheduler.state_dict(),
                          'step':step+1,'config':cfg,'world_size':world,'manifest_hash':mh,'training_signature':signature('training'),
                          'rank_states':rank_states,'best':best,'best_model':best_state,'amp':{'precision':cfg['precision'],'scaler':None},'torch_version':str(torch.__version__)}
                        save_torch(out/f'checkpoint-{step+1:06}.pt',state)
                    if world>1:dist.barrier()
                if rank==0:print(f'{cfg["variant"]} global_step={step+1}/{cfg["updates"]} loss={totals["loss"]:.6f}',flush=True)
        digest_now=parameter_digest(net.state_dict());all_digests=[None]*world
        if world>1:dist.all_gather_object(all_digests,digest_now)
        else:all_digests=[digest_now]
        if len(set(all_digests))!=1:raise AssertionError('Ranks diverged')
        result={'rank':rank,'step':end,'updates_this_process':end-begin,'counts':counts,'parameters':sum(p.numel() for p in net.parameters()),'parameter_sha256':digest_now,
                'seconds':time.perf_counter()-started,'profile':cfg['profile'],'world_size':world,'device':str(device),'full_training_completed':end==cfg['updates'] and cfg['profile']!='diagnostic'}
        write_json(out/f'rank-{rank}-result.json',result)
        if rank==0:
            if best is not None:
                if best_state is None:raise AssertionError('Best model state missing')
                write_model(out/'best-model.pt',best_state,cfg['variant'],{'step':best['step'],'seed':cfg['seed'],'dataset_manifest_sha256':mh,'selected_on':'val'})
                write_json(out/'selection.json',{'step':best['step'],'parameter_sha256':best['parameter_sha256'],'split':'val','primary':best['summary']['primary_metric'],
                    'success_rate':best['summary']['success_rate'],'material_error':best['summary']['material_error_observed_mean']})
            write_json(out/'result.json',{'status':'completed' if end==cfg['updates'] else 'stopped_at_requested_step','global_step':end,'world_size':world,'config':cfg,
                'best_step':best['step'] if best else None,'ranks_equal':True,'parameter_sha256':digest_now,'full_training_completed':result['full_training_completed']})
        if world>1:dist.barrier()
    finally:
        if dist.is_initialized():dist.destroy_process_group()

def launch(data,config,output,resume=None,stop_after=None):
    cfg=validate(load_json(config));data=str(Path(data).resolve());config=str(Path(config).resolve());output=str(Path(output).resolve())
    if Path(output).exists():raise FileExistsError(output)
    resume=str(Path(resume).resolve()) if resume else None;world=cfg['world_size']
    if world==1:_worker(0,1,None,data,config,output,resume,stop_after)
    else:
        rendezvous=Path(tempfile.mkdtemp(prefix='lab154-ddp-'))/'store'
        mp.spawn(_worker,args=(world,rendezvous.as_uri(),data,config,output,resume,stop_after),nprocs=world,join=True)
    return load_json(Path(output)/'result.json')
