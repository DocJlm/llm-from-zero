"""Bounded original-source checks for conditioning, VP targets, CFG and interfaces."""
from pathlib import Path
from datetime import datetime,timezone
from contextlib import nullcontext
from functools import partial,reduce
from operator import mul
from inspect import isfunction
from typing import Any,Dict,List,Optional,Tuple,Union
from unittest.mock import patch
from abc import ABC,abstractmethod
import argparse,ast,hashlib,json,math,sys,traceback,types

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent


def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();out=args.output.resolve()
    if out.exists():ap.error('Use a new output directory; preserve evidence')
    out.mkdir(parents=True);inp=json.loads((HERE/'c3-inputs-v1.json').read_bytes())
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),command=sys.argv,checks=[],nodes=[],source_files=[],failure=None,
        inputs=[identity(HERE/p) for p in ['C3_CONDITIONING_SPEC_V1.md','c3-inputs-v1.json','c3_conditioning_probe.py']],
        source_commit=inp['source_commit'],GPU_used=False,optimizer_updates=0,full_pipeline_run=False,
        pretrained_weights_downloaded=False,distributed_backend_initialized=False)
    try:
        sources={}
        for name in ['conditioning-source','conditioning-support','cog-support','cog-code']:
            m=json.loads((ROOT/f'research/manifests/multimodal-video-generation-{name}-v1.json').read_bytes())
            assert m['commit']==inp['source_commit']
            for r in m['files']:
                assert all(identity(ROOT/r['path'])[k]==r[k] for k in ['path','bytes','sha256']);sources[r['source_path']]=r
        dep=json.loads((ROOT/'research/manifests/multimodal-video-timesformer-runtime-v1.json').read_bytes())
        for r in dep['files']+[dep['wheel']]:assert identity(ROOT/r['path'])==r
        sys.path.insert(0,str(ROOT/dep['isolated_package_root']))
        import torch,numpy as np,einops,yaml
        assert torch.__version__=='2.9.1+cpu' and einops.__version__=='0.8.1'
        torch.set_num_threads(1);torch.manual_seed(inp['seed'])
        report['runtime']=dict(python=sys.version,torch=torch.__version__,einops=einops.__version__,device='cpu',threads=1)
        state=dict(world=1,rank=0)
        mpu=types.SimpleNamespace(get_data_parallel_world_size=lambda:state['world'],get_data_parallel_rank=lambda:state['rank'],
            get_model_parallel_world_size=lambda:1,get_model_parallel_group=lambda:None)
        env=dict(torch=torch,nn=torch.nn,F=torch.nn.functional,np=np,math=math,partial=partial,reduce=reduce,mul=mul,
            rearrange=einops.rearrange,repeat=einops.repeat,Dict=Dict,List=List,Optional=Optional,Tuple=Tuple,Union=Union,Any=Any,
            ABC=ABC,abstractmethod=abstractmethod,nullcontext=nullcontext,isfunction=isfunction,exists=lambda v:v is not None,
            ListConfig=list,OmegaConf=dict,mpu=mpu,BaseMixin=torch.nn.Module,BaseModel=torch.nn.Module,
            non_conflict=lambda f:f,attention_fn_default=lambda *a,**k:None,
            str_to_dtype={'fp32':torch.float32,'fp16':torch.float16,'bf16':torch.bfloat16})

        def load(name,names,owner=None):
            p=ROOT/sources[name]['path'];s=p.read_text(encoding='utf8');pool=ast.parse(s).body
            if owner:pool=next(n for n in pool if isinstance(n,ast.ClassDef) and n.name==owner).body
            nodes=[n for n in pool if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
            assert {n.name for n in nodes}==set(names)
            for n in nodes:report['nodes'].append(dict(file=name,name=(owner+'.' if owner else '')+n.name,start=n.lineno,end=n.end_lineno,
                sha256=hashlib.sha256(ast.get_source_segment(s,n).encode()).hexdigest()))
            exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env)

        load('sat/sgm/util.py',['append_dims','expand_dims_like','append_zero','default'])
        load('sat/sgm/modules/diffusionmodules/util.py',['make_beta_schedule'])
        load('sat/sgm/modules/diffusionmodules/discretizer.py',['generate_roughly_equally_spaced_steps','Discretization','ZeroSNRDDPMDiscretization'])
        load('sat/sgm/modules/diffusionmodules/denoiser_scaling.py',['VideoScaling'])
        load('sat/sgm/modules/diffusionmodules/denoiser.py',['Denoiser'])
        load('sat/sgm/modules/diffusionmodules/loss.py',['StandardDiffusionLoss','VideoDiffusionLoss'])
        load('sat/sgm/modules/diffusionmodules/guiders.py',['VanillaCFG','DynamicCFG'])
        load('sat/sgm/modules/diffusionmodules/sampling_utils.py',['NoDynamicThresholding'])
        load('sat/sgm/modules/diffusionmodules/sigma_sampling.py',['DiscreteSampling'])
        load('sat/sgm/modules/diffusionmodules/sampling.py',['BaseDiffusionSampler','VideoDDIMSampler'])
        load('sat/sgm/modules/encoders/modules.py',['AbstractEmbModel','GeneralConditioner'])
        load('sat/dit_video_concat.py',['ImagePatchEmbeddingMixin','unpatchify','modulate','AdaLNMixin','DiffusionTransformer'])

        def factory(cfg):
            key=cfg if isinstance(cfg,str) else cfg['target']
            if key=='scaling':return env['VideoScaling']()
            if key=='weight':return lambda x:torch.ones_like(x)
            if key=='noise-pair':return lambda n,return_idx=False:(torch.tensor(inp['alpha']),torch.tensor([101,202]))
            if key=='index-table':return lambda n,**kw:torch.arange(n,dtype=torch.float32)
            if key.endswith('NoDynamicThresholding'):return env['NoDynamicThresholding']()
            raise AssertionError('Unapproved dependency '+key)
        env['instantiate_from_config']=factory
        report['substitutions']=['whitelist factory for finite scaling/weight/noise/table/NoDynamicThresholding dependencies',
            'BaseMixin/BaseModel=nn.Module; SAT base initialization never reached in C308',
            'C303 deterministic text embedder and manual conditioner wiring; no T5/tokenizer',
            'C305 Identity norms/attention/MLP, original modulation/gates only',
            'C302 fixed noise and size1 broadcast/get_rank adapter; no distributed backend',
            'C306 denoiser returns fixed branch values; only denoise/CFG, no sampler state update',
            'C307 data-parallel query simulation, no processes/communication']

        def close(a,b,tol=1e-12):torch.testing.assert_close(a,torch.as_tensor(b,dtype=a.dtype).reshape(a.shape),atol=tol,rtol=0)

        def rotation():
            a=torch.tensor(.6,dtype=torch.float64);b=(1-a*a).sqrt();z=2.;eps=-1.;zt=a*z+b*eps;v=a*eps-b*z
            skip,scale,cin,idx=env['VideoScaling']()(a,idx=torch.tensor(7))
            clean=skip*zt+scale*v;pred=skip*zt+scale*(v+.25);loss=(pred-z)**2/(1-a*a)
            close(zt,.4);close(v,-2.2);close(clean,2);close(loss,.0625)
            skip0,out0,_,_=env['VideoScaling']()(torch.tensor(0.,dtype=torch.float64),idx=torch.tensor(999))
            close(skip0*eps+out0*(-z),2)
            return dict(noised=zt.item(),v=v.item(),recovered=clean.item(),v_error=.25,weighted_loss=loss.item(),pure_noise_endpoint_recovered=True)

        def loss_call():
            clean=torch.tensor(inp['clean']).reshape(2,1,1,1,1).repeat(1,3,1,1,1).float()
            noise=torch.tensor(inp['noise']).reshape(2,1,1,1,1).repeat(1,3,1,1,1).float()
            a=torch.tensor(inp['alpha']).reshape(2,1,1,1,1);b=(1-a*a).sqrt()
            v=a*noise-b*clean;delta=torch.tensor(inp['v_error']).reshape(2,1,1,1,1)
            seen=[]
            def network(x,t,c,**kw):
                close(x,a*clean+b*noise,1e-6);assert t.tolist()==[101,202];seen.append(dict(idx=t.tolist(),shape=list(x.shape)))
                return v+delta
            loss=env['VideoDiffusionLoss'](sigma_sampler_config='noise-pair')
            den=env['Denoiser']('weight','scaling')
            batch={'txt':['left','right']}
            def cond(bat):assert bat is batch;return {'crossattn':torch.ones(2,1,1)}
            with patch.object(torch,'randn_like',return_value=noise),patch.object(torch.distributed,'get_rank',return_value=0),patch.object(torch.distributed,'broadcast',return_value=None) as bc:
                actual=loss(network,den,cond,clean,batch)
            close(actual,inp['expected_loss'],1e-6);assert bc.call_count==3
            return dict(loss=actual.tolist(),network_calls=seen,broadcast_adapter_calls=bc.call_count,optimizer_updates=0)

        def conditioning():
            class Embed(env['AbstractEmbModel']):
                def forward(self,text):return torch.stack([torch.full((2,3),7.+i) for i in range(len(text))])
            emb=Embed();emb.input_key='txt';emb.is_trainable=False;emb.ucg_rate=.5;emb.legacy_ucg_val=None
            m=env['GeneralConditioner'].__new__(env['GeneralConditioner']);torch.nn.Module.__init__(m)
            m.embedders=torch.nn.ModuleList([emb]);m.cor_embs=[];m.cor_p=[]
            batch={'txt':['a','b']}
            with patch.object(torch,'bernoulli',return_value=torch.tensor([1.,0.])):dropped=m(batch)['crossattn']
            close(dropped[0],torch.full((2,3),7.));close(dropped[1],torch.zeros(2,3))
            c,u=m.get_unconditional_conditioning(batch,{'txt':['','']},force_uc_zero_embeddings=['txt'])
            assert torch.count_nonzero(u['crossattn']).item()==0 and emb.ucg_rate==.5
            close(c['crossattn'][1],torch.full((2,3),8.))
            return dict(training_sample_nonzero=[torch.count_nonzero(t).item() for t in dropped],
                inference_conditional=c['crossattn'].tolist(),inference_unconditional=u['crossattn'].tolist(),rate_restored=emb.ucg_rate,
                image_condition_not_part_of_this_embedder=True)

        def patching():
            rows=[];x=torch.arange(32,dtype=torch.float64).reshape(1,2,1,4,4)
            for patch_size in inp['patches']:
                width=math.prod(patch_size);m=env['ImagePatchEmbeddingMixin'](1,width,patch_size,text_hidden_size=width).double()
                m.proj.weight.copy_(torch.eye(width,dtype=torch.float64));m.proj.bias.zero_()
                m.text_proj.weight.copy_(torch.eye(width,dtype=torch.float64));m.text_proj.bias.zero_()
                kw=dict(images=x,rope_T=2//patch_size[0],rope_H=2,rope_W=2,encoder_outputs=torch.full((1,1,width),-99.,dtype=torch.float64))
                tokens=m.word_embedding_forward(None,**kw)
                reconstructed=env['unpatchify'](tokens[:,1:],1,patch_size,2,2,rope_T=kw['rope_T'],rope_H=2,rope_W=2)
                close(reconstructed,x);close(tokens[:,0],torch.full((1,width),-99.,dtype=torch.float64))
                assert tokens.shape[1]-1==8//patch_size[0]
                rows.append(dict(patch=patch_size,output_shape=list(tokens.shape),first_visual_patch=tokens[0,1].tolist(),max_roundtrip_error=(x-reconstructed).abs().max().item()))
            return dict(rows=rows,learned_projection=False)

        def modulation():
            class IdentityOp(torch.nn.Module):
                def forward(self,x,*a,**kw):return x
            m=env['AdaLNMixin'](hidden_size=4,num_layers=1,time_embed_dim=2,compressed_num_frames=2,qk_ln=False)
            layer=types.SimpleNamespace(input_layernorm=torch.nn.Identity(),post_attention_layernorm=torch.nn.Identity(),attention=IdentityOp(),mlp=IdentityOp())
            m.transformer=types.SimpleNamespace(layers=[layer],layernorm_order='pre')
            m.adaLN_modulations[0][-1].weight.zero_();bias=m.adaLN_modulations[0][-1].bias;bias.zero_()
            bias.reshape(12,4)[2]=1;bias.reshape(12,4)[6]=2;bias.reshape(12,4)[8]=1
            y=m.layer_forward(torch.ones(1,3,4),None,text_length=1,layer_id=0,emb=torch.zeros(1,2))
            close(y[:,0],torch.full((1,4),4.));close(y[:,1:],torch.full((1,2,4),2.))
            return dict(output=y.tolist(),actual_attention_executed=False,expert_routing_executed=False)

        def guidance():
            cfg=env['DynamicCFG'](**inp['cfg']);x=torch.tensor([10.,20.],dtype=torch.float64)
            points=[]
            for step,expected in [(0,1.),(25,1+3*(1-math.cos(math.pi/32))),(50,7.)]:
                value=cfg(x,torch.tensor(.5),torch.tensor(step)).item();assert math.isclose(value,10+10*expected,abs_tol=1e-12)
                points.append(dict(step=step,coefficient=expected,output=value))
            class RecordingCFG(env['DynamicCFG']):
                def __call__(self,x,sigma,step_index,scale=None):
                    rows.append(dict(step_index=step_index.item(),coefficient=self.scale_schedule(sigma,step_index.item())))
                    return super().__call__(x,sigma,step_index,scale)
            rows=[];g=RecordingCFG(**inp['cfg']);obj=types.SimpleNamespace(guider=g,num_steps=50)
            schedule=env['ZeroSNRDDPMDiscretization'](num_timesteps=inp['schedule_steps'])
            alpha,timesteps=schedule(50,do_append_zero=False,return_idx=True)
            def denoiser(xx,s,c,**kw):return torch.tensor([10.,20.]).reshape(2,1,1,1,1)
            for i,t in enumerate(reversed(timesteps.tolist())):
                env['VideoDDIMSampler'].denoise(obj,torch.zeros(1,1,1,1,1),denoiser,alpha[i:i+1],
                    {'crossattn':torch.ones(1,1,1)},{'crossattn':torch.zeros(1,1,1)},timestep=torch.tensor(t),idx=50-i)
                rows[-1]['training_index']=t
            assert rows[0]['step_index']==-949 and rows[-1]['step_index']==31
            decreases=sum(b['coefficient']<a['coefficient'] for a,b in zip(rows,rows[1:]));assert decreases>0
            return dict(direct_hand_calculated_points=points,actual_denoise_calls=rows,decreases=decreases,sampler_state_updates=0)

        def stratification():
            rows=[]
            for world,groups in [(16,4),(20,5)]:
                state.update(world=world,rank=0)
                sampler=env['DiscreteSampling']('index-table',10,uniform_sampling=True,group_num=groups)
                allowed=set();samples=[]
                for rank in range(world):
                    state['rank']=rank;g=rank//sampler.group_width;allowed.update(range(g*sampler.sigma_interval,(g+1)*sampler.sigma_interval))
                    _,idx=sampler(3,return_idx=True);assert all(g*sampler.sigma_interval<=v<(g+1)*sampler.sigma_interval for v in idx.tolist())
                    samples.append(dict(rank=rank,indices=idx.tolist()))
                assert sorted(allowed)==list(range(8 if groups==4 else 10))
                rows.append(dict(world=world,groups=groups,interval=sampler.sigma_interval,allowed_indices=sorted(allowed),samples=samples))
            state.update(world=1,rank=0);return dict(rows=rows,multiprocess_run=False)

        def legacy_config():
            row=sources['sat/configs/cogvideox_5b.yaml'];cfg=yaml.safe_load((ROOT/row['path']).read_text(encoding='utf8'))['model']['network_config']['params']
            cfg['transformer_args']=types.SimpleNamespace(**cfg['transformer_args'])
            try:env['DiffusionTransformer'](**cfg)
            except TypeError as exc:
                assert 'not subscriptable' in str(exc)
                return dict(expected_exception=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
                    configuration=row,model_initialized=False,model_feature_success=False)
            raise AssertionError('Expected scalar patch incompatibility')

        cases=[rotation,loss_call,conditioning,patching,modulation,guidance,stratification,legacy_config]
        with torch.no_grad():
            for index,fn in enumerate(cases,301):
                try:report['checks'].append(dict(id=f'C{index}',passed=True,kind='expected_interface_exception' if index==308 else 'finite_check',detail=fn()))
                except Exception:report['checks'].append(dict(id=f'C{index}',passed=False,error=traceback.format_exc()))
        report['source_files']=[sources[p] for p in sorted({n['file'] for n in report['nodes']})]
        report['passed']=len(report['checks'])==inp['expected_checks'] and all(c['passed'] for c in report['checks'])
    except Exception:report['failure']=traceback.format_exc();report['passed']=False
    finally:
        report['completed_at']=datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(json.dumps(dict(output=str(out/'report.json'),passed=report['passed'],checks=[{k:c[k] for k in ['id','passed']} for c in report['checks']],failure=report['failure']),ensure_ascii=False))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__':main()
