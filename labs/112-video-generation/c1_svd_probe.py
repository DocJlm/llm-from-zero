"""Bounded CPU execution of read SVD definitions; no weights, training, or full pipeline."""
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple, Union
from abc import ABC, abstractmethod
from inspect import isfunction
import argparse
import ast
import hashlib
import json
import logging
import math
import os
import sys
import traceback
import types
import warnings

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CODE = ROOT/'.references/multimodal-video-generation/svd-v1/code'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('Existing output refused; retain the original evidence.')
    inputs = json.loads((HERE/'c1-inputs-v1.json').read_bytes())
    output.mkdir(parents=True)
    report = dict(started_at=datetime.now(timezone.utc).isoformat(), command=sys.argv,
                  scope='seven finite CPU source/interface checks, including one expected input-path defect',
                  source_commit=inputs['source_commit'], checks=[], nodes=[], source_files=[], warnings=[], failure=None,
                  learned_model_runs=0, pretrained_weights_downloaded=False, full_pipeline_run=False,
                  optimizer_updates=0, GPU_used=False,
                  inputs=[identity(HERE/name) for name in ['C1_SVD_LATENT_SPEC_V1.md', 'c1-inputs-v1.json', 'c1_svd_probe.py']])
    try:
        manifests = [json.loads((ROOT/f'research/manifests/multimodal-video-generation-svd-{tag}-v1.json').read_bytes())
                     for tag in ['code', 'support']]
        sources = {r['source_path']: r for manifest in manifests for r in manifest['files']}
        for manifest in manifests:
            assert manifest['commit'] == inputs['source_commit']
        for row in sources.values():
            assert all(identity(ROOT/row['path'])[k] == row[k] for k in ['path', 'bytes', 'sha256'])
        dependency = json.loads((ROOT/'research/manifests/multimodal-video-timesformer-runtime-v1.json').read_bytes())
        for row in dependency['files']:
            assert identity(ROOT/row['path']) == row
        assert identity(ROOT/dependency['wheel']['path']) == dependency['wheel']
        sys.path.insert(0, str(ROOT/dependency['isolated_package_root']))
        import torch
        import numpy as np
        import einops
        from einops import rearrange, repeat
        from packaging import version
        from PIL import Image
        assert torch.__version__ == '2.9.1+cpu' and einops.__version__ == '0.8.1'
        torch.set_num_threads(1)
        torch.manual_seed(inputs['seed'])
        report['runtime'] = dict(python=sys.version, torch=torch.__version__, einops=einops.__version__,
                                 device='cpu', threads=torch.get_num_threads(),
                                 einops_manifest=identity(ROOT/'research/manifests/multimodal-video-timesformer-runtime-v1.json'))
        env = dict(torch=torch, nn=torch.nn, np=np, math=math, version=version, rearrange=rearrange, repeat=repeat,
                   logpy=logging.getLogger('svd-lab112'), XFORMERS_IS_AVAILABLE=False, ABC=ABC,
                   abstractmethod=abstractmethod, Any=Any, Callable=Callable, Iterable=Iterable, Dict=Dict,
                   List=List, Optional=Optional, Tuple=Tuple, Union=Union, isfunction=isfunction,
                   Path=Path, os=os, Image=Image)

        def load(name, names, class_name=None):
            source = (CODE/name).read_text(encoding='utf8')
            module = ast.parse(source)
            pool = module.body
            if class_name:
                pool = next(n for n in pool if isinstance(n, ast.ClassDef) and n.name == class_name).body
            selected = [n for n in pool if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
            assert {n.name for n in selected} == set(names)
            for node in selected:
                report['nodes'].append(dict(file=name, name=(class_name+'.' if class_name else '')+node.name,
                                           start=node.lineno, end=node.end_lineno,
                                           original_segment_sha256=hashlib.sha256(ast.get_source_segment(source, node).encode()).hexdigest()))
            exec(compile(ast.Module(body=selected, type_ignores=[]), str(CODE/name), 'exec'), env)

        load('sgm/util.py', ['exists', 'default', 'append_dims'])
        load('sgm/modules/diffusionmodules/model.py', ['nonlinearity', 'Normalize', 'Upsample', 'Downsample',
             'ResnetBlock', 'AttnBlock', 'make_attn', 'Encoder', 'Decoder'])
        load('sgm/modules/autoencoding/temporal_ae.py', ['AE3DConv'])
        load('sgm/modules/distributions/distributions.py', ['DiagonalGaussianDistribution'])
        load('sgm/modules/diffusionmodules/util.py', ['normalization', 'GroupNorm32'])
        load('sgm/modules/diffusionmodules/guiders.py', ['Guider', 'LinearPredictionGuider'])
        load('sgm/modules/diffusionmodules/denoiser_scaling.py', ['DenoiserScaling', 'VScalingWithEDMcNoise'])
        load('sgm/models/diffusion.py', ['decode_first_stage'], 'DiffusionEngine')
        load('scripts/sampling/simple_video_sample.py', ['sample'])

        def check(key, label, function):
            try:
                with torch.no_grad(), warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always')
                    detail = function()
                report['warnings'].extend(dict(check=key, message=str(w.message)) for w in caught)
                report['checks'].append(dict(id=key, label=label, passed=True, detail=detail))
            except Exception:
                report['checks'].append(dict(id=key, label=label, passed=False, error=traceback.format_exc()))

        def close(actual, expected, tolerance):
            expected = torch.as_tensor(expected, dtype=actual.dtype).reshape(actual.shape)
            torch.testing.assert_close(actual, expected, atol=tolerance, rtol=0)

        def shape_probe():
            config = inputs['small_autoencoder']
            encoder, decoder = env['Encoder'](**config).eval(), env['Decoder'](**config).eval()
            x = torch.linspace(-1, 1, math.prod(inputs['encoder_input_shape'])).reshape(inputs['encoder_input_shape'])
            x[2] = x[0]
            moments = encoder(x)
            mode = env['DiagonalGaussianDistribution'](moments).mode()
            decoded = decoder(mode)
            assert list(moments.shape) == [3,8,2,3]
            assert list(mode.shape) == [3,4,2,3]
            assert list(decoded.shape) == [3,3,16,24]
            assert all(torch.isfinite(v).all().item() for v in [moments, mode, decoded])
            torch.testing.assert_close(mode[0], mode[2], atol=1e-6, rtol=0)
            return dict(moments=list(moments.shape), mode=list(mode.shape), decoded=list(decoded.shape),
                        encoder_parameters=sum(p.numel() for p in encoder.parameters()),
                        decoder_parameters=sum(p.numel() for p in decoder.parameters()),
                        repeat_frame_max_difference=(mode[0]-mode[2]).abs().max().item(),
                        random_initialization=True, reconstruction_quality_measured=False, temporal_decoder_executed=False)

        def make_conv():
            module = env['AE3DConv'](1, 1, video_kernel_size=[3,1,1], kernel_size=1).double().eval()
            module.weight.fill_(1); module.bias.zero_()
            module.time_mix_conv.weight.fill_(1); module.time_mix_conv.bias.zero_()
            return module

        def convolution_probe():
            module = make_conv()
            x = torch.tensor(inputs['convolution_values'], dtype=torch.float64).reshape(-1,1,1,1)
            full = module(x, timesteps=4)
            split = torch.cat([module(part, timesteps=len(part)) for part in x.split(2)])
            perturbed = x.clone(); perturbed[2] += 10
            next_frame_changed = module(perturbed, timesteps=4)
            close(full, inputs['convolution_expected_full'], 1e-12)
            close(split, inputs['convolution_expected_split'], 1e-12)
            assert next_frame_changed[1].item() == 16
            close(module(x, timesteps=4, skip_video=True), inputs['convolution_values'], 1e-12)
            return dict(full=full.flatten().tolist(), split=split.flatten().tolist(), second_after_future_perturbation=16,
                        weights='controlled ones, zero biases; actual AE3DConv only')

        def wrapper_probe():
            class Marker: pass
            env['VideoDecoder'] = Marker
            module, calls = make_conv(), []
            def decode(z, **kwargs):
                calls.append(dict(timesteps=kwargs['timesteps'], latent=z.flatten().tolist()))
                return module(z, timesteps=kwargs['timesteps'])
            first = types.SimpleNamespace(decoder=Marker(), decode=decode)
            engine = types.SimpleNamespace(first_stage_model=first, scale_factor=inputs['wrapper_scale'],
                                           en_and_decode_n_samples_a_time=None, disable_first_stage_autocast=True)
            z = torch.tensor(inputs['wrapper_values'], dtype=torch.float64).reshape(-1,1,1,1)*engine.scale_factor
            full = env['decode_first_stage'](engine, z)
            whole_calls = calls.copy(); calls.clear()
            engine.en_and_decode_n_samples_a_time = 2
            split = env['decode_first_stage'](engine, z)
            close(full, inputs['wrapper_expected_full'], 1e-12)
            close(split, inputs['wrapper_expected_split'], 1e-12)
            assert [r['timesteps'] for r in whole_calls] == [5]
            assert [r['timesteps'] for r in calls] == [2,2,1]
            return dict(full=full.flatten().tolist(), split=split.flatten().tolist(), full_calls=whole_calls,
                        split_calls=calls, substitutions=['first_stage_model adapter', 'VideoDecoder type marker'],
                        original_engine_method_unmodified=True, full_video_decoder=False)

        def normalization_probe():
            norm = env['normalization'](32).eval()
            x = torch.tensor(inputs['normalization_values'], dtype=torch.float32).reshape(1,1,4,1,1).repeat(1,32,1,1,1)
            full = norm(x)
            split = torch.cat([norm(part) for part in x.split(2, dim=2)], dim=2)
            expected = torch.tensor([-1.5,-.5,.5,1.5])/math.sqrt(1.25+1e-5)
            expected_split = torch.tensor([-.5,.5,-.5,.5])/math.sqrt(.25+1e-5)
            close(full[0,0], expected, 1e-6); close(split[0,0], expected_split, 1e-6)
            assert not torch.allclose(full, split)
            return dict(full_channel=full[0,0].flatten().tolist(), split_channel=split[0,0].flatten().tolist(),
                        mode='eval', actual_helper='normalization -> GroupNorm32', full_time_resblock_executed=False)

        def guidance_probe():
            guider = env['LinearPredictionGuider'](max_scale=2.5, num_frames=4, min_scale=1.0)
            branches = torch.cat([torch.full((8,1,1,1),10.), torch.full((8,1,1,1),20.)])
            a = guider(branches, torch.tensor(1.))
            b = guider(branches, torch.tensor(10.))
            close(a, inputs['guidance_expected'], 0); close(b, inputs['guidance_expected'], 0)
            return dict(scale=guider.scale.tolist(), output=a.flatten().tolist(), sigma_change_affects_output=False,
                        learned_denoiser_executed=False)

        def scaling_probe():
            values = env['VScalingWithEDMcNoise']()(torch.tensor([3.], dtype=torch.float64))
            expected = [.1, -3/math.sqrt(10), 1/math.sqrt(10), math.log(3)/4]
            for actual, value in zip(values, expected): close(actual, [value], 1e-12)
            return dict(c_skip=values[0].item(), c_out=values[1].item(), c_in=values[2].item(), c_noise=values[3].item())

        def input_path_probe():
            image_path = output/'original-rgb-65x64.png'
            Image.new('RGB', tuple(inputs['malformed_cli_input_size_wh']), (30,80,130)).save(image_path)
            loads = []
            def fake_load(*args, **kwargs):
                loads.append(dict(config=args[0], device=args[1]))
                return None, None
            env['load_model'] = fake_load
            try:
                env['sample'](input_path=str(image_path), device='cpu', output_folder=str(output/'unused-media-output'))
            except Exception as exc:
                assert type(exc).__name__ == inputs['malformed_cli_expected_exception'], repr(exc)
                assert 'input_image' in str(exc)
                assert len(loads) == 1 and not (output/'unused-media-output').exists()
                return dict(outcome='expected upstream limitation observed', exception=type(exc).__name__, message=str(exc),
                            trace=traceback.format_exc(), input=identity(image_path), load_model_stub_calls=loads,
                            actual_models_loaded=0, preprocessing_passed=False, sampling_called=False)
            raise AssertionError('Expected non-divisible input-path defect did not occur')

        for key, label, function in [
            ('C01','small original spatial autoencoder shape',shape_probe),
            ('C02','actual temporal convolution boundary',convolution_probe),
            ('C03','original decode wrapper with recording adapter',wrapper_probe),
            ('C04','actual normalization temporal statistics',normalization_probe),
            ('C05','original frame-axis guidance',guidance_probe),
            ('C06','original V scaling with EDM noise input',scaling_probe),
            ('C07','expected CLI resize limitation',input_path_probe),
        ]:
            check(key,label,function)
        used = sorted({r['file'] for r in report['nodes']})
        report['source_files'] = [identity(CODE/name) for name in used]
        for row in report['source_files']:
            assert identity(ROOT/row['path']) == row
    except Exception:
        report['failure'] = traceback.format_exc()
    report['passed'] = report['failure'] is None and len(report['checks']) == 7 and all(r['passed'] for r in report['checks'])
    report['finished_at'] = datetime.now(timezone.utc).isoformat()
    with (output/'report.json').open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(passed=report['passed'], groups=len(report['checks']),
                         failed=[r['id'] for r in report['checks'] if not r['passed']],
                         error=report['failure'], report=str(output/'report.json')), ensure_ascii=False))
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
