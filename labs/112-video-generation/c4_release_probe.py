"""First-run bounded checks of the official Cog SAT v1.0 source and declared reader adapters."""
from pathlib import Path
from datetime import datetime, timezone
from functools import partial
from inspect import isfunction
from typing import Dict, Union, Tuple, Any
from abc import abstractmethod
from unittest.mock import patch
import argparse
import ast
import hashlib
import json
import math
import sys
import traceback
import types
import c_release_interfaces_v1 as reader

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def identity(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output.resolve()
    if out.exists(): parser.error('Preserve evidence: choose a new output directory')
    out.mkdir(parents=True)
    inputs = json.loads((HERE/'c4-inputs-v1.json').read_bytes())
    report = dict(started_at=datetime.now(timezone.utc).isoformat(), command=sys.argv,
                  inputs=[identity(HERE/p) for p in ['C4_RELEASE_SPEC_V1.md', 'c4-inputs-v1.json',
                          'c4_release_probe.py', 'c_release_interfaces_v1.py']],
                  checks=[], nodes=[], source_files=[], failure=None, full_model_run=False,
                  checkpoint_weights_loaded=False, GPU_used=False, distributed_backend_initialized=False,
                  optimizer_updates=0, prior_checks_rerun=False, source_commit=inputs['source_commit'])
    try:
        sources = {}
        for stem in ['release', 'release-support']:
            manifest = json.loads((ROOT/f'research/manifests/multimodal-video-generation-{stem}-v1.json').read_bytes())
            assert manifest['commit'] == inputs['source_commit'] == reader.COG_SAT_COMMIT
            for row in manifest['files']:
                assert all(identity(ROOT/row['path'])[k] == row[k] for k in ['path','bytes','sha256'])
                sources[row['source_path']] = row
        dep = json.loads((ROOT/'research/manifests/multimodal-video-timesformer-runtime-v1.json').read_bytes())
        for row in dep['files']+[dep['wheel']]: assert identity(ROOT/row['path']) == row
        sys.path.insert(0, str(ROOT/dep['isolated_package_root']))
        import torch
        import numpy as np
        import einops
        import yaml
        from PIL import Image, __version__ as pillow_version
        torch.set_num_threads(1)
        report['runtime'] = dict(python=sys.version, torch=torch.__version__, einops=einops.__version__,
                                pillow=pillow_version, device='cpu', threads=1)
        env = dict(torch=torch, nn=torch.nn, math=math, np=np, partial=partial, isfunction=isfunction,
                   Dict=Dict, Union=Union, Tuple=Tuple, Any=Any, abstractmethod=abstractmethod,
                   exists=lambda x:x is not None, ListConfig=list, OmegaConf=dict,
                   BaseMixin=torch.nn.Module, rearrange=einops.rearrange, repeat=einops.repeat,
                   VideoDecoder=type('UnusedVideoDecoderMarker', (), {}))

        def load(file, names, owner=None):
            source = (ROOT/sources[file]['path']).read_text(encoding='utf8'); tree = ast.parse(source)
            pool = tree.body if owner is None else next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name==owner).body
            nodes = [n for n in pool if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
            assert {n.name for n in nodes} == set(names)
            for n in nodes:
                report['nodes'].append(dict(file=file, name=(owner+'.' if owner else '')+n.name,
                    start=n.lineno, end=n.end_lineno, kind='definition',
                    sha256=hashlib.sha256(ast.get_source_segment(source,n).encode()).hexdigest()))
            exec(compile(ast.Module(body=nodes, type_ignores=[]), str(ROOT/sources[file]['path']), 'exec'),env)

        load('sat/sgm/util.py',['default','append_dims','append_zero'])
        load('sat/sgm/modules/diffusionmodules/util.py',['make_beta_schedule'])
        load('sat/sgm/modules/diffusionmodules/sampling_utils.py',['NoDynamicThresholding'])
        load('sat/sgm/modules/diffusionmodules/discretizer.py',
             ['generate_roughly_equally_spaced_steps','Discretization','ZeroSNRDDPMDiscretization'])
        load('sat/sgm/modules/diffusionmodules/guiders.py',['VanillaCFG','DynamicCFG'])
        load('sat/sgm/modules/diffusionmodules/sampling.py',['BaseDiffusionSampler','VideoDDIMSampler','VPSDEDPMPP2MSampler'])
        load('sat/dit_video_concat.py',['ImagePatchEmbeddingMixin','unpatchify'])
        load('sat/vae_modules/cp_enc_dec.py',['Upsample3D'])
        load('sat/diffusion_video.py',['encode_first_stage','decode_first_stage'], 'SATVideoDiffusionEngine')
        def factory(cfg):
            target=cfg['target'].split('.')[-1]; params=cfg.get('params',{})
            if target not in ['NoDynamicThresholding','ZeroSNRDDPMDiscretization','DynamicCFG']:
                raise ValueError('Unapproved factory target '+target)
            return env[target](**params)
        env['instantiate_from_config']=factory
        cfg=yaml.safe_load((ROOT/sources['sat/configs/cogvideox_5b.yaml']['path']).read_text(encoding='utf8'))['model']
        cfg_i2v=yaml.safe_load((ROOT/sources['sat/configs/cogvideox_5b_i2v.yaml']['path']).read_text(encoding='utf8'))['model']
        sampler_params=dict(cfg['sampler_config']['params']);sampler_params.update(device='cpu',verbose=False)
        Progress=reader.make_progress_sampler(env['VPSDEDPMPP2MSampler'])
        cond={'crossattn':torch.ones(1,1)};uc={'crossattn':torch.zeros(1,1)}
        noise_input=torch.full((1,1,1,1,1),.25)

        def patch_roundtrip():
            model=env['ImagePatchEmbeddingMixin'](1,4,2).double()
            with torch.no_grad():
                model.proj.weight.copy_(torch.eye(4,dtype=torch.float64).reshape(4,1,2,2));model.proj.bias.zero_()
                x=torch.arange(32,dtype=torch.float64).reshape(1,2,1,4,4)
                tokens=model.word_embedding_forward(None,images=x)
                restored=env['unpatchify'](tokens,c=1,p=2,w=2,h=2)
            assert tokens.shape==(1,8,4) and tokens[0,0].tolist()==[0,1,4,5] and torch.equal(x,restored)
            for settings,model_id in [(cfg,'cog5b-t2v'),(cfg_i2v,'cog5b-i2v')]:
                params=settings['network_config']['params'];plan=reader.cog_plan(model_id)
                assert [params['hidden_size'],params['in_channels'],params['patch_size'],params['patch_size']]==plan['patch_weight_shape']
            return dict(tokens_shape=list(tokens.shape),first_patch=tokens[0,0].tolist(),exact_roundtrip=True,
                        release_conv2d_weight_shape=list(model.proj.weight.shape),full_5B_created=False)

        def decode_loop():
            file='sat/sample_video.py';source=(ROOT/sources[file]['path']).read_text(encoding='utf8')
            wanted=[211,214,215,216,232]
            nodes=sorted([n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.stmt) and n.lineno in wanted],key=lambda n:n.lineno)
            assert [n.lineno for n in nodes]==wanted
            for n in nodes:
                report['nodes'].append(dict(file=file,name='sampling_main:'+str(n.lineno),start=n.lineno,end=n.end_lineno,
                    kind='statement',sha256=hashlib.sha256(ast.get_source_segment(source,n).encode()).hexdigest()))
            compiled=compile(ast.Module(body=nodes,type_ignores=[]),str(ROOT/sources[file]['path']),'exec')
            rows=[]
            for T,expected in zip(inputs['latent_frames'],inputs['expected_frames']):
                calls=[];up=env['Upsample3D'](1,False,compress_time=True)
                def decode(z,clear_fake_cp_cache):
                    calls.append(dict(values=z[0,0,:,0,0].tolist(),clear=clear_fake_cp_cache))
                    return up(up(z))
                local=dict(torch=torch,T=T,model=types.SimpleNamespace(scale_factor=.7),
                    first_stage_model=types.SimpleNamespace(decode=decode),
                    samples_z=torch.arange(T,dtype=torch.float64).reshape(1,1,T,1,1)*.7)
                exec(compiled,local)
                assert local['recon'].shape[2]==expected
                assert [r['clear'] for r in calls]==[False]*(len(calls)-1)+[True]
                assert reader.cog_plan('cog5b-t2v',T)['output_frames']==expected
                rows.append(dict(T=T,output_frames=expected,calls=calls))
            try:reader.cog_plan('cog5b-t2v',12)
            except ValueError:pass
            else:raise AssertionError('Even latent frame input was accepted')
            return dict(rows=rows,actual_full_VAE=False,cache_flags_recorded_not_real_cache=True)

        def scale_path():
            calls=[]
            def encode(x):calls.append(['encode',list(x.shape)]);return x
            def decode(z,**kw):calls.append(['decode',list(z.shape)]);return z
            carrier=types.SimpleNamespace(scale_factor=.7,latent_input=False,en_and_decode_n_samples_a_time=None,
                disable_first_stage_autocast=True,first_stage_model=types.SimpleNamespace(encode=encode,decode=decode,decoder=object()))
            rows=[]
            for T in [1,9]:
                x=torch.full((1,1,T,1,1),2.,dtype=torch.float64)
                z=env['encode_first_stage'](carrier,x,None);back=env['decode_first_stage'](carrier,z)
                torch.testing.assert_close(z,x*.7,atol=1e-12,rtol=0);torch.testing.assert_close(back,x,atol=1e-12,rtol=0)
                rows.append(dict(T=T,encoded=z.flatten().tolist(),decoded=back.flatten().tolist()))
            return dict(rows=rows,adapter_calls=calls,full_VAE=False)

        def finite_sample(progress):
            sampler=(Progress if progress else env['VPSDEDPMPP2MSampler'])(**sampler_params)
            calls=[]
            def denoiser(x,alpha,c,**kw):
                calls.append(dict(training_indices=kw['idx'].tolist(),alpha=alpha.tolist(),input_shape=list(x.shape)))
                return c['crossattn'].reshape(x.shape[0],1,1,1,1).expand_as(x)
            torch.manual_seed(inputs['seed']); original_random=torch.randn_like
            with patch.object(torch,'randn_like',wraps=original_random) as rnd:
                output=sampler(denoiser,noise_input.clone(),cond,uc=uc)
                random_calls=rnd.call_count
            assert len(calls)==50 and all(r['input_shape'][0]==2 for r in calls) and random_calls==97
            indices=[int(r['training_indices'][0]) for r in calls]
            assert indices[0]==999 and indices[-1]==19
            values=[reader.progress_cfg(i,50) if progress else 1+6*(1-math.cos(math.pi*((50-t)/50)**5))/2 for i,t in enumerate(indices)]
            assert math.isclose(output.item(),values[-1],abs_tol=1e-5)
            if progress:
                assert values[0]==1 and values[-1]==7 and all(a<=b for a,b in zip(values,values[1:]))
                try:sampler(denoiser,noise_input.clone(),cond,uc=uc,num_steps=10)
                except ValueError:pass
                else:raise AssertionError('mismatched steps accepted')
            else:assert sum(a>b for a,b in zip(values,values[1:]))==24
            return dict(output=output.item(),training_indices=indices,cfg_coefficients=values,
                        solver_steps=50,denoiser_batch_calls=len(calls),logical_branch_evaluations=100,
                        randn_like_calls=random_calls,progress_policy=progress,trained_denoiser=False)

        def recovery():
            sampler=Progress(**sampler_params)
            def denoiser(x,alpha,c,**kw):return .2*x+c['crossattn'].reshape(x.shape[0],1,1,1,1)
            x,sin,alphas,n,cc,uu,ts=sampler.prepare_sampling_loop(noise_input.clone(),cond,uc)
            assert n==51
            def step(i,x,old):
                return sampler.sampler_step(old,None if i==0 else sin*alphas[i-1],sin*alphas[i],sin*alphas[i+1],
                    denoiser,x,cc,uc=uu,idx=50-i,timestep=ts[-(i+1)])
            torch.manual_seed(inputs['seed']);old=None;saved=None
            for i in range(50):
                x,old=step(i,x,old)
                if i+1==inputs['checkpoint_after_steps']:
                    saved=dict(x=x.clone(),old=old.clone(),next_i=i+1,rng=torch.get_rng_state().clone(),previous_alpha=alphas[i].clone())
            final=x.clone()
            def resume(drop_old=False,wrong_rng=False):
                torch.set_rng_state(saved['rng'])
                if wrong_rng:torch.randn(7)
                xx=saved['x'].clone();oo=None if drop_old else saved['old'].clone()
                for i in range(saved['next_i'],50):xx,oo=step(i,xx,oo)
                return xx
            correct=resume();missing_history=resume(drop_old=True);bad_rng=resume(wrong_rng=True)
            assert torch.equal(correct,final) and not torch.equal(missing_history,final) and not torch.equal(bad_rng,final)
            return dict(completed_steps=saved['next_i'],full=final.item(),restored=correct.item(),
                missing_history=missing_history.item(),wrong_rng=bad_rng.item(),bitwise_restored=True,
                checkpoint_fields=['x','old_denoised','previous_alpha','next_index','CPU_RNG','configuration/source identity'],
                scope='same CPU solver/oracle; not full model or cross-device restoration')

        def preprocessing():
            source=out/'original-65x64.png'
            image=Image.new('RGB',(65,64));image.putdata([(x*3,y*3,180 if x<32 else 40) for y in range(64) for x in range(65)])
            image.save(source)
            results=[]
            for model,size,crop in [('svd14',[1024,1009],[0,216,1024,792]),('cog5b-i2v',[720,709],[0,114,720,594])]:
                target=out/(model+'.png');row=reader.prepare_image(source,target,model)
                assert row['geometry']['resized_wh']==size and row['geometry']['crop_ltrb']==crop
                with Image.open(target) as readback:assert list(readback.size)==row['geometry']['output_wh'] and readback.mode=='RGB'
                try:reader.prepare_image(source,target,model)
                except FileExistsError:pass
                else:raise AssertionError('Overwrite accepted')
                row['file']=identity(target);results.append(row)
            return dict(input=identity(source),outputs=results,original_sampling_script_executed=False)

        cases=[patch_roundtrip,decode_loop,scale_path,lambda:finite_sample(False),lambda:finite_sample(True),recovery,preprocessing]
        with torch.no_grad():
            for i,function in enumerate(cases,401):
                try:report['checks'].append(dict(id=f'C{i}',passed=True,detail=function()))
                except Exception:report['checks'].append(dict(id=f'C{i}',passed=False,error=traceback.format_exc()))
        used={r['file'] for r in report['nodes']}|{'sat/configs/cogvideox_5b.yaml','sat/configs/cogvideox_5b_i2v.yaml'}
        report['source_files']=[sources[k] for k in sorted(used)]
        report['substitutions']=['SAT BaseMixin -> nn.Module; tiny controlled Conv2d',
            'C402 original statement block with 2 original no-conv Upsample3D operators instead of VAE',
            'C403 first stage identity adapter; original encode/decode control',
            'C404-406 original solver with constant/linear oracle denoiser, whitelist config factory',
            'C405-406 declared progress-CFG adapter; no quality or learned model claim',
            'C407 new Pillow input preparation, not original sample() pipeline']
        report['passed']=len(report['checks'])==inputs['expected_checks'] and all(r['passed'] for r in report['checks'])
    except Exception:
        report['failure']=traceback.format_exc();report['passed']=False
    finally:
        report['completed_at']=datetime.now(timezone.utc).isoformat()
        with (out/'report.json').open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(passed=report['passed'],checks=[{k:r[k] for k in ['id','passed']} for r in report['checks']],
                         failure=report['failure'],output=str(out/'report.json')),ensure_ascii=False))
    if not report['passed']:raise SystemExit(1)


if __name__ == '__main__':main()
