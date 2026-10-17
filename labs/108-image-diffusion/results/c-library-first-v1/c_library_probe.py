"""Bounded CPU API/structure probe, no trained weights or complete sampling chain."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,platform,socket,sys,traceback

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
CACHE=ROOT/'.references/multimodal-image-diffusion/c-open-v1'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def identity(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def write(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();out=args.out.resolve()
    if out.exists():ap.error('output exists')
    if not out.parent.is_dir():ap.error('output parent missing')
    manifest=read(ROOT/'research/manifests/multimodal-image-diffusion-c-open-v1.json')
    for item in manifest['files']+manifest['extracted_wheel_files']:
        p=ROOT/item['path'];assert p.is_file() and identity(p)['sha256']==item['sha256'],item['path']
    inp=read(HERE/'c-library-input-v1.json');assert inp['version']=='C-library-v1'
    out.mkdir();start=datetime.now(timezone.utc).isoformat();checks=[]
    for name in ['C_LIBRARY_PROBE_SPEC_V1.md','c-library-input-v1.json','c_library_probe.py']:
        (out/name).write_bytes((HERE/name).read_bytes())
    def check(name,passed,**detail):checks.append({'name':name,'passed':bool(passed),**detail})
    try:
        os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TRANSFORMERS_OFFLINE='1',USE_TF='0',USE_FLAX='0')
        def no_connect(*args,**kwargs):raise RuntimeError('network disabled for C finite probe')
        socket.socket.connect=no_connect;socket.socket.connect_ex=no_connect
        package=CACHE/'wheel-package';sys.path.insert(0,str(package))
        import numpy as np
        import torch
        import diffusers
        from diffusers import UNet2DModel,DDPMScheduler,DDIMScheduler
        from diffusers.models.attention_processor import Attention
        from diffusers.training_utils import EMAModel
        assert Path(diffusers.__file__).resolve().is_relative_to(package.resolve())
        assert diffusers.__version__=='0.35.2'
        torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.set_default_dtype(torch.float32)
        torch.use_deterministic_algorithms(True);torch.manual_seed(inp['initialization_seed'])
        config=read(CACHE/'model/config.json');scheduler_config=read(CACHE/'model/scheduler_config.json')
        model=UNet2DModel.from_config(config).cpu().float().eval()
        params=[{'name':n,'shape':list(p.shape),'count':p.numel(),'dtype':str(p.dtype)} for n,p in model.named_parameters()]
        attentions=[{'name':n,'heads':m.heads,'processor':type(m.processor).__name__} for n,m in model.named_modules() if isinstance(m,Attention)]
        check('parameter-registration',sum(p['count'] for p in params)==35746307 and len(params)==328,
              parameters=sum(p['count'] for p in params),parameter_tensors=len(params))
        check('six-single-head-attentions',len(attentions)==6 and all(a['heads']==1 for a in attentions),modules=attentions)
        trace=[];handles=[]
        def hook(name):
            def record(module,inputs,output):
                tensor=output[0] if isinstance(output,tuple) else output
                trace.append({'name':name,'shape':list(tensor.shape)})
            return record
        for n,m in model.named_modules():
            if n in ['down_blocks.'+str(i) for i in range(4)]+['mid_block']+['up_blocks.'+str(i) for i in range(4)]:
                handles.append(m.register_forward_hook(hook(n)))
        x=torch.linspace(-1,1,3072).reshape(1,3,32,32)
        with torch.inference_mode():y=model(x,torch.tensor([500])).sample
        for h in handles:h.remove()
        np.save(out/'random-initialized-forward.npy',y.cpu().numpy(),allow_pickle=False)
        expected=[[1,128,16,16],[1,256,8,8],[1,256,4,4],[1,256,4,4],[1,256,4,4],
                  [1,256,8,8],[1,256,16,16],[1,256,32,32],[1,128,32,32]]
        check('actual-forward-shapes',list(y.shape)==[1,3,32,32] and torch.isfinite(y).all().item()
              and [r['shape'] for r in trace]==expected,trace=trace,output_shape=list(y.shape))
        write(out/'model-structure.json',{'resolved_config':dict(model.config),'parameters':params,'attentions':attentions,
               'trace':trace,'trained_weights_loaded':False,'input_sha256':hashlib.sha256(x.numpy().tobytes()).hexdigest(),
               'output_sha256':hashlib.sha256(y.numpy().tobytes()).hexdigest()})
        ddpm=DDPMScheduler.from_config(scheduler_config)
        check('checkpoint-scheduler-contract',ddpm.config.variance_type=='fixed_large' and ddpm.config.prediction_type=='epsilon'
              and ddpm.config.num_train_timesteps==1000 and ddpm.config.clip_sample and not ddpm.config.thresholding)
        schedules={}
        for name,steps,spacing in [('ddpm1000-leading',1000,'leading'),('ddim50-leading',50,'leading'),
                                  ('ddim50-trailing',50,'trailing'),('ddim100-trailing',100,'trailing'),
                                  ('ddim50-linspace',50,'linspace'),('ddim333-trailing',333,'trailing')]:
            cls=DDPMScheduler if name.startswith('ddpm') else DDIMScheduler
            sch=cls.from_config(scheduler_config,timestep_spacing=spacing);sch.set_timesteps(steps)
            times=sch.timesteps.tolist();mismatch=[]
            for i,t in enumerate(times[:-1]):
                actual=int(sch.previous_timestep(t)) if name.startswith('ddpm') else t-1000//steps
                if actual!=times[i+1]:mismatch.append({'index':i,'current':t,'listed_next':times[i+1],'step_target':actual})
            schedules[name]={'times':times,'mismatches':mismatch,'first':times[0],'last':times[-1]}
            target=inp['expected_time_mismatches'].get(name,0)
            check(name+'-targets',len(times)==steps and len(mismatch)==target,mismatch_count=len(mismatch),first=times[0],last=times[-1])
        write(out/'scheduler-times.json',schedules)
        scalar=lambda v:torch.tensor([[[[v]]]],dtype=torch.float32)
        def ddim_formula(sch,t,prev,sample,noise,rederive=False):
            a=float(sch.alphas_cumprod[t]);b=float(sch.alphas_cumprod[prev]) if prev>=0 else float(sch.final_alpha_cumprod)
            pred=max(-1,min(1,(sample-(1-a)**.5*noise)/a**.5))
            eps=(sample-a**.5*pred)/(1-a)**.5 if rederive else noise
            return b**.5*pred+(1-b)**.5*eps
        def close(a,b):return abs(a-b)<=2e-6+2e-6*abs(b)
        s=DDIMScheduler.from_config(scheduler_config,timestep_spacing='linspace');s.set_timesteps(50)
        mismatch=schedules['ddim50-linspace']['mismatches'][0];t=mismatch['current']
        observed=float(s.step(scalar(.2),t,scalar(.3),eta=0,use_clipped_model_output=False).prev_sample.item())
        actual=ddim_formula(s,t,mismatch['step_target'],.3,.2);listed=ddim_formula(s,t,mismatch['listed_next'],.3,.2)
        check('ddim-mismatch-actual-step',close(observed,actual) and abs(actual-listed)>1e-6,
              **mismatch,observed=observed,formula_step_target=actual,formula_listed_next=listed)
        s=DDPMScheduler.from_config(scheduler_config,timestep_spacing='trailing');s.set_timesteps(50);t=int(s.timesteps[-1])
        g=torch.Generator('cpu').manual_seed(123)
        observed=float(s.step(scalar(0),t,scalar(.5),generator=g).prev_sample.item())
        pred=min(1,.5/float(s.alphas_cumprod[t])**.5)
        z=float(torch.randn((1,1,1,1),generator=torch.Generator('cpu').manual_seed(123)).item())
        expected=pred+float(s._get_variance(t))**.5*z
        check('ddpm-trailing-terminal-noise',t==19 and int(s.previous_timestep(t))==-1 and close(observed,expected)
              and abs(observed-pred)>1e-6,time=t,observed=observed,predicted_x0=pred,formula=expected,
              variance=float(s._get_variance(t)),noise=z)
        ddpm.set_timesteps(1000);g=torch.Generator('cpu').manual_seed(123);state=g.get_state().clone()
        result=ddpm.step(scalar(0),0,scalar(.5),generator=g)
        check('ddpm-full-clean-endpoint',torch.equal(g.get_state(),state) and torch.equal(result.prev_sample,result.pred_original_sample))
        s=DDIMScheduler.from_config(scheduler_config,timestep_spacing='trailing');s.set_timesteps(50);variants={}
        for rederive in [False,True]:
            observed=float(s.step(scalar(-1),499,scalar(1),eta=0,use_clipped_model_output=rederive).prev_sample.item())
            expected=ddim_formula(s,499,479,1,-1,rederive)
            variants[str(rederive)]={'observed':observed,'formula':expected}
            check('ddim-clip-rederive-'+str(rederive),close(observed,expected),observed=observed,formula=expected)
        check('ddim-clip-conventions-differ',abs(variants['True']['observed']-variants['False']['observed'])>.001)
        param=torch.nn.Parameter(torch.tensor([0.]));ema=EMAModel([param],decay=.9999,use_ema_warmup=True,power=.75,inv_gamma=1.,foreach=False)
        ema_values=[]
        for value in [2.,0.]:
            with torch.no_grad():param.fill_(value)
            ema.step([param]);ema_values.append({'decay':ema.cur_decay_value,'shadow':float(ema.shadow_params[0].item())})
        expected_decay=1-2**(-.75)
        check('actual-library-ema-warmup',ema_values[0]=={'decay':0.,'shadow':2.} and close(ema_values[1]['shadow'],2*expected_decay),
              steps=ema_values,expected_second_decay=expected_decay)
        check('cpu-only-no-cuda-context',not torch.cuda.is_initialized())
        write(out/'checks.json',{'checks':checks,'passed':all(c['passed'] for c in checks),'actual_pretrained_results':None})
        files=[identity(p) for p in sorted(out.iterdir())]
        write(out/'report.json',{'started_at':start,'finished_at':datetime.now(timezone.utc).isoformat(),
             'environment':{'python':platform.python_version(),'torch':torch.__version__,'numpy':np.__version__,
                            'diffusers':diffusers.__version__,'platform':platform.platform(),'threads':torch.get_num_threads()},
             'checks':len(checks),'checks_passed':sum(c['passed'] for c in checks),'passed':all(c['passed'] for c in checks),
             'random_initialized_network_forwards':1,'training_updates':0,'complete_sampling_chains':0,'model_weights_downloaded':False,
             'network_connect_blocked':True,'files':files})
        print(json.dumps({'passed':all(c['passed'] for c in checks),'checks':len(checks),'files':len(files)+1,'training_updates':0}))
        return 0 if all(c['passed'] for c in checks) else 1
    except Exception:
        write(out/'failure.json',{'started_at':start,'failed_at':datetime.now(timezone.utc).isoformat(),'traceback':traceback.format_exc(),'partial_outputs_preserved':True})
        raise
if __name__=='__main__':sys.exit(main())
