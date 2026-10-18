"""Finite CPU probes of fixed read CogVideoX AST; no weights or full generation."""
from datetime import datetime, timezone
from pathlib import Path
from typing import Union, Tuple
from unittest.mock import patch
import argparse
import ast
import hashlib
import json
import math
import sys
import traceback
import types

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def identity(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists(): parser.error('Retain existing output; choose a new directory.')
    inp = json.loads((HERE/'c2-inputs-v1.json').read_bytes())
    out.mkdir(parents=True)
    report = dict(started_at=datetime.now(timezone.utc).isoformat(), command=sys.argv, source_commit=inp['source_commit'],
                  inputs=[identity(HERE/p) for p in ['C2_COG_TEMPORAL_SPEC_V1.md','c2-inputs-v1.json','c2_cog_probe.py']],
                  source_files=[], nodes=[], checks=[], failure=None, optimizer_updates=0,
                  pretrained_weights_downloaded=False, datasets_downloaded=False, full_pipeline_run=False,
                  GPU_used=False, distributed_backend_initialized=False)
    try:
        sources = {}
        for tag in ['code','support']:
            man = json.loads((ROOT/f'research/manifests/multimodal-video-generation-cog-{tag}-v1.json').read_bytes())
            assert man['commit'] == inp['source_commit']
            for r in man['files']:
                assert all(identity(ROOT/r['path'])[k] == r[k] for k in ['path','bytes','sha256'])
                sources[r['source_path']] = r
        dep = json.loads((ROOT/'research/manifests/multimodal-video-timesformer-runtime-v1.json').read_bytes())
        for r in dep['files']: assert identity(ROOT/r['path']) == r
        assert identity(ROOT/dep['wheel']['path']) == dep['wheel']
        sys.path.insert(0, str(ROOT/dep['isolated_package_root']))
        import torch
        import numpy as np
        import einops
        assert torch.__version__ == '2.9.1+cpu' and einops.__version__ == '0.8.1'
        torch.set_num_threads(1); torch.manual_seed(inp['seed'])
        report['runtime'] = dict(python=sys.version, torch=torch.__version__, einops=einops.__version__, device='cpu', threads=1)
        report['dependency_manifest'] = identity(ROOT/'research/manifests/multimodal-video-timesformer-runtime-v1.json')
        env = dict(torch=torch, nn=torch.nn, F=torch.nn.functional, np=np, math=math,
                   rearrange=einops.rearrange, Union=Union, Tuple=Tuple,
                   _CONTEXT_PARALLEL_SIZE=1, _CONTEXT_PARALLEL_GROUP=object(),
                   default=lambda value, fallback: fallback if value is None else value)

        def load(name, names, owner=None):
            p = ROOT/sources[name]['path']; source = p.read_text(encoding='utf8'); tree = ast.parse(source)
            pool = tree.body if owner is None else next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==owner).body
            nodes = [n for n in pool if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
            assert {n.name for n in nodes} == set(names)
            for n in nodes:
                report['nodes'].append(dict(file=name,name=(owner+'.' if owner else '')+n.name,start=n.lineno,end=n.end_lineno,
                    original_segment_sha256=hashlib.sha256(ast.get_source_segment(source,n).encode()).hexdigest()))
            exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env)

        load('sat/sgm/util.py',['get_context_parallel_group','get_context_parallel_world_size',
                              'get_context_parallel_rank','get_context_parallel_group_rank'])
        load('sat/vae_modules/utils.py',['SafeConv3d']); env['Conv3d'] = env['SafeConv3d']
        load('sat/vae_modules/cp_enc_dec.py',['cast_tuple','divisible_by','is_odd','nonlinearity',
             '_conv_split','_conv_gather','_fake_cp_pass_from_previous_rank','_drop_from_previous_rank',
             '_ConvolutionScatterToContextParallelRegion','_ConvolutionGatherFromContextParallelRegion',
             '_FakeCPConvolutionPassFromPreviousRank','conv_scatter_to_context_parallel_region',
             'conv_gather_from_context_parallel_region','fake_cp_pass_from_previous_rank',
             'ContextParallelCausalConv3d','ContextParallelGroupNorm','Normalize','SpatialNorm3D','Normalize3D',
             'Upsample3D','DownSample3D','ContextParallelResnetBlock3D','ContextParallelEncoder3D','ContextParallelDecoder3D'])
        load('sat/vae_modules/regularizers.py',['DiagonalGaussianDistribution'])
        load('sat/diffusion_video.py',['decode_first_stage'],'SATVideoDiffusionEngine')

        class RecordingParent(torch.nn.Module):
            def decode(self,z,**kwargs):
                return self.decoder(z,**kwargs)
        env['VideoAutoencodingEngine'] = RecordingParent
        load('sat/vae_modules/autoencoder.py',['VideoAutoencoderInferenceWrapper'])
        used = {r['file'] for r in report['nodes']}
        report['source_files'] = [sources[n] for n in sorted(used)]
        report['substitutions'] = ['distributed get_rank=0/get_world_size=1, CP state size1/local sentinel',
                                  'wrapper parent recording decode adapter for C206/C207 only',
                                  'C206/C207 decoder: three real unweighted upsamplers, no full VAE',
                                  'default helper implements only non-callable fallback used here']

        def close(a,b,tol=1e-12):
            torch.testing.assert_close(a,torch.as_tensor(b,dtype=a.dtype).reshape(a.shape),atol=tol,rtol=0)

        def down_up(frames):
            x=torch.arange(frames,dtype=torch.float64).reshape(1,1,frames,1,1).expand(1,1,frames,8,8).clone()
            shapes=[list(x.shape)]
            h=x
            for compress in [True,True,False]:
                h=env['DownSample3D'](1,False,compress_time=compress)(h); shapes.append(list(h.shape))
            z=h
            for compress in [True,True,False]: h=env['Upsample3D'](1,False,compress_time=compress)(h)
            return z,h,shapes

        def aligned():
            rows=[]
            for f in inp['aligned_frames']:
                z,h,shapes=down_up(f)
                assert list(z.shape)==[1,1,1+(f-1)//4,1,1] and list(h.shape)==[1,1,f,8,8]
                if f==17:
                    close(z,[0,2.5,6.5,10.5,14.5])
                    close(h[0,0,:,0,0],[0]+[v for v in [2.5,6.5,10.5,14.5] for _ in range(4)])
                rows.append(dict(input_frames=f,down_shapes=shapes,latent_values=z.flatten().tolist(),decoded_shape=list(h.shape)))
            return dict(rows=rows,lossless=False)

        def unaligned():
            z,h,shapes=down_up(inp['unaligned_frames'])
            assert [s[2] for s in shapes]==[16,8,4,4] and h.shape[2]==13
            return dict(down_shapes=shapes,decoded_shape=list(h.shape),unsupported_exact_roundtrip=True)

        def make_conv():
            m=env['ContextParallelCausalConv3d'](1,1,(3,1,1)).double().eval()
            m.conv.weight.fill_(1); m.conv.bias.zero_(); return m

        def convolution():
            x=torch.tensor(inp['conv_values'],dtype=torch.float64).reshape(1,1,-1,1,1)
            full=make_conv()(x); close(full,inp['conv_full'])
            parts=x.split(2,dim=2)
            m=make_conv(); no_cache=torch.cat([m(p) for p in parts],dim=2)
            close(no_cache,inp['conv_without_cache'])
            m=make_conv(); ys=[m(p,clear_cache=i==len(parts)-1) for i,p in enumerate(parts)]
            cached=torch.cat(ys,dim=2); close(cached,inp['conv_full']); assert m.cache_padding is None
            changed=x.clone(); changed[:,:,3]+=10; y=make_conv()(changed)
            close(y[:,:,:3],full[:,:,:3]); close(y,[3,4,6,19,22])
            return dict(full=full.flatten().tolist(),reset_chunks=no_cache.flatten().tolist(),cached=cached.flatten().tolist(),
                        perturbed=y.flatten().tolist(),final_cache_cleared=True,stride=1)

        def normalization():
            x=torch.arange(4,dtype=torch.float32).reshape(1,1,4,1,1).repeat(1,32,1,1,1)
            m=env['Normalize'](32,gather=False).eval(); g=env['Normalize'](32,gather=True).eval()
            y=m(x); close(y[0,0,:,0,0],[-1.5/math.sqrt(1.25+1e-6),-.5/math.sqrt(1.25+1e-6),.5/math.sqrt(1.25+1e-6),1.5/math.sqrt(1.25+1e-6)],1e-6)
            close(g(x),y,1e-6)
            altered=x.clone(); altered[:,:,3]=13; future=m(altered)
            split=torch.cat([m(p) for p in x.split(2,dim=2)],dim=2)
            assert abs(future[0,0,0].item()-y[0,0,0].item())>0.1 and not torch.allclose(split,y)
            return dict(full=y[0,0,:,0,0].tolist(),future_changed=future[0,0,:,0,0].tolist(),
                        split=split[0,0,:,0,0].tolist(),gather_size1_equal=True,eval_mode=True)

        def small_network():
            torch.manual_seed(inp['seed'])
            enc=env['ContextParallelEncoder3D'](**inp['small_config']).eval()
            dec=env['ContextParallelDecoder3D'](**inp['small_config']).eval()
            x=torch.linspace(-1,1,3*17*8*8).reshape(1,3,17,8,8)
            moments=enc(x); z=env['DiagonalGaussianDistribution'](moments).mode(); y=dec(z)
            assert list(moments.shape)==[1,32,5,1,1] and list(z.shape)==[1,16,5,1,1] and list(y.shape)==[1,3,17,8,8]
            changed=x.clone(); changed[:,:,-1]+=5
            z2=env['DiagonalGaussianDistribution'](enc(changed)).mode()
            delta=(z2[:,:,0]-z[:,:,0]).abs().max().item(); assert delta>1e-7
            assert all(torch.isfinite(v).all().item() for v in [moments,z,y,z2])
            return dict(moments=list(moments.shape),latent=list(z.shape),decoded=list(y.shape),
                        first_latent_future_perturbation_max_delta=delta,encoder_parameters=sum(p.numel() for p in enc.parameters()),
                        decoder_parameters=sum(p.numel() for p in dec.parameters()),random_initialization=True,
                        reconstruction_quality_measured=False,decoder_use_cp=True)

        def control_setup():
            calls=[]
            class ShapeDecoder(torch.nn.Module):
                def forward(self,z,clear_fake_cp_cache=True,use_cp=True):
                    calls.append(dict(frames=z.shape[2],values=z.flatten().tolist(),use_cp=use_cp,clear_cache=clear_fake_cp_cache))
                    for compress in [True,True,False]: z=env['Upsample3D'](1,False,compress_time=compress)(z,fake_cp=use_cp)
                    return z
            wrapper=env['VideoAutoencoderInferenceWrapper'](cp_size=1); wrapper.decoder=ShapeDecoder()
            engine=types.SimpleNamespace(scale_factor=inp['engine_scale'],en_and_decode_n_samples_a_time=None,first_stage_model=wrapper)
            return engine,calls

        def control():
            engine,calls=control_setup()
            z=torch.arange(inp['engine_latent_frames'],dtype=torch.float64).reshape(1,1,-1,1,1)*inp['engine_scale']
            y=env['decode_first_stage'](engine,z)
            assert list(y.shape)==[1,1,48,8,8]
            close(y[0,0,:,0,0],[float(v) for v in range(1,13) for _ in range(4)])
            assert len(calls)==6 and all(c['frames']==2 and c['use_cp'] is False for c in calls)
            assert [c['clear_cache'] for c in calls]==[False]*5+[True]
            return dict(calls=calls,output_shape=list(y.shape),output_time_values=y[0,0,:,0,0].tolist(),
                        engine_first_requested_use_cp=True,wrapper_cp_size=1,original_vae_executed=False)

        def boundary():
            engine,calls=control_setup()
            try: env['decode_first_stage'](engine,torch.zeros(1,1,1,1,1,dtype=torch.float64))
            except RuntimeError as exc:
                assert 'non-empty' in str(exc) and not calls
                return dict(expected_exception=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
                            decoder_calls=0,model_feature_success=False)
            raise AssertionError('Expected empty reconstruction list exception')

        def scalar_count():
            rows=[]
            for f in [17,49]:
                fz=1+(f-1)//4
                svd=3*f*64/(4*f); cog=3*f*64/(16*fz)
                assert svd==48 and math.isclose(cog,40.8 if f==17 else 588/13)
                rows.append(dict(frames=f,latent_frames=fz,svd_scalar_ratio=svd,cog_scalar_ratio=cog,position_ratio=f/fz))
            return dict(rows=rows,hardware_measurement=False)

        cases=[('C201',aligned),('C202',unaligned),('C203',convolution),('C204',normalization),
               ('C205',small_network),('C206',control),('C207',boundary),('C208',scalar_count)]
        with patch.object(torch.distributed,'get_rank',return_value=0), patch.object(torch.distributed,'get_world_size',return_value=1), \
             patch.object(torch.distributed,'isend',side_effect=AssertionError('communication forbidden')), \
             patch.object(torch.distributed,'irecv',side_effect=AssertionError('communication forbidden')), \
             patch.object(torch.distributed,'all_gather',side_effect=AssertionError('communication forbidden')), torch.no_grad():
            for key,fn in cases:
                try: report['checks'].append(dict(id=key,passed=True,kind='expected_boundary_exception' if key=='C207' else 'finite_check',detail=fn()))
                except Exception: report['checks'].append(dict(id=key,passed=False,error=traceback.format_exc()))
        report['passed']=len(report['checks'])==inp['expected_checks'] and all(c['passed'] for c in report['checks'])
        report['finite_checks']=7; report['expected_boundary_exception_checks']=1
    except Exception:
        report['passed']=False; report['failure']=traceback.format_exc()
    finally:
        report['completed_at']=datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(output=str(out/'report.json'),passed=report['passed'],checks=[{k:c[k] for k in ['id','passed']} for c in report['checks']],failure=report['failure']),ensure_ascii=False))
    if not report['passed']: raise SystemExit(1)


if __name__=='__main__': main()
