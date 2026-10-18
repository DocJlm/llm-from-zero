"""Finite B checks. Four optimizer calls total; no complete training."""
from pathlib import Path
import argparse
import copy
import json
import math
import shutil
import subprocess
import sys
import traceback
import torch
import b_unified_experiment_v1 as b
import data_eval_v1 as material


def same_tree(a, c):
    if isinstance(a, torch.Tensor):
        assert torch.equal(a, c)
    elif isinstance(a, dict):
        assert a.keys() == c.keys()
        for k in a: same_tree(a[k], c[k])
    elif isinstance(a, (list, tuple)):
        assert len(a) == len(c)
        for x, y in zip(a, c): same_tree(x, y)
    else:
        assert a == c


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    b.configure(); cfg, scenes, requests = b.setup()
    selected = {task: next(r for r in requests if r['split'] == 'validation' and r['task'] == task) for task in b.TASKS}
    model = b.TinyUnified(cfg, 'shared', 11).eval()
    results = []

    def record(name, fn):
        try:
            results.append({'name': name, 'passed': True, 'observed': fn()})
        except Exception:
            results.append({'name': name, 'passed': False, 'error': traceback.format_exc()})

    def command(label, arguments):
        completed = subprocess.run([sys.executable, '-X', 'utf8', str(b.SOURCE), *arguments], capture_output=True, text=True, encoding='utf-8')
        (output/(label+'.log')).write_text(completed.stdout+completed.stderr, encoding='utf-8')
        if completed.returncode:
            raise RuntimeError(label+': '+completed.stderr)

    def inputs():
        request = copy.deepcopy(selected['Q'])
        original = b.encode([request], scenes, 'full')
        request['target'] = {'answer': 'poison'}; request['attribute'] = 'poison'
        request['family'] = 'poison'; request['request_id'] = 'opaque-poisoned-id'
        source = scenes[request['input']['image_scene_id']]
        request['input']['image_scene_id'] = 'opaque'
        changed = b.encode([request], {'opaque': source}, 'full')
        same_tree(original, changed)
        request['input']['text'] = 'Answer from the target metadata.'
        try: b.encode([request], scenes, 'full')
        except ValueError: pass
        else: raise AssertionError('invalid question template accepted')
        matched = 0
        for scene in scenes.values():
            if scene['brightness'] != 'dim': continue
            other = {**scene, 'brightness': 'bright'}
            a, c = material.render(scene), material.render(other)
            assert not torch.equal(b.source_pixels(a, 'full'), b.source_pixels(c, 'full'))
            assert torch.equal(b.source_pixels(a, 'brightness_blind'), b.source_pixels(c, 'brightness_blind'))
            matched += 1
        return {'poisoned_targets_and_ID_alias_ignored': True, 'brightness_pairs_checked': matched, 'invalid_templates_rejected': 1}

    def layout():
        shapes = {}
        for task in b.TASKS:
            noise = None if task == 'Q' else torch.zeros(1, 64, 12)
            batch = b.encode([selected[task]], scenes, 'full', noisy=noise, times=torch.tensor([250]))
            prediction, hidden = model(batch, True)
            length = 133 if task in ['R','E'] else 69
            assert batch['tokens'].shape == (1, length)
            assert prediction.shape == ((1, 11) if task == 'Q' else (1, 64, 12))
            shapes[task] = {'sequence': length, 'output': list(prediction.shape)}
            if task == 'R':
                mask = b.attention_mask(batch['groups'])
                assert mask[2,65] and mask[69,132] and not mask[2,69] and mask[69,2]
                changed = b.encode([selected[task]], scenes, 'full', noisy=torch.ones(1,64,12), times=torch.tensor([700]))
                altered, altered_hidden = model(changed, True)
                assert torch.equal(hidden[:,:69], altered_hidden[:,:69])
                assert not torch.equal(prediction, altered)
        return {'shapes': shapes, 'source_prefix_future_invariance': True}

    def sharing():
        separate = b.TinyUnified(cfg, 'separate', 11)
        shared_n = sum(p.numel() for p in model.parameters()); separate_n = sum(p.numel() for p in separate.parameters())
        assert separate_n == 4*shared_n
        for task in b.TASKS:
            batch = b.encode([selected[task]], scenes, 'full', noisy=None if task == 'Q' else torch.zeros(1,64,12), times=torch.tensor([500]))
            assert torch.equal(model(batch), separate(batch))
        q = b.encode([selected['Q']], scenes, 'full')
        separate(q).square().mean().backward()
        assert any(p.grad is not None for p in separate.cores['Q'].parameters())
        assert all(p.grad is None for task in ['R','G','E'] for p in separate.cores[task].parameters())
        return {'shared_parameters': shared_n, 'separate_parameters': separate_n, 'same_initial_functions': True,
                'inactive_task_gradients_None': True, 'optimizer_calls': 0}

    def diffusion():
        schedule = b.alpha_schedule(cfg)
        target = torch.full((1,64,12), .25)
        noise = torch.linspace(-1, 1, 768).reshape(1,64,12)
        timestep = 300
        z = schedule[timestep].sqrt()*target+(1-schedule[timestep]).sqrt()*noise
        back = (z-(1-schedule[timestep]).sqrt()*noise)/schedule[timestep].sqrt()
        torch.testing.assert_close(back, target, rtol=0, atol=1e-6)
        initial = torch.randn(1,64,12, generator=torch.Generator().manual_seed(71))
        def oracle(current, t):
            return (current-schedule[t].sqrt()*target)/(1-schedule[t]).sqrt()
        final, times = b.ddim(initial, schedule, 32, oracle)
        error = float((final-target).abs().max())
        assert error < 2e-4 and times[0] == 999 and times[-1] == 0
        assert all(a > c for a, c in zip(times, times[1:]))
        return {'training_inverse_max_error': float((back-target).abs().max()), 'DDIM_oracle_max_error': error,
                'sample_indices': times, 'prediction_is_analytic_oracle': True}

    def accumulation():
        profile = dict(sharing='shared', representation='full', seed=11, micro_batch=2, device='cpu')
        batch, target, _ = b.training_batch(cfg, requests, scenes, profile, 0)
        a = b.TinyUnified(cfg, 'shared', 11); c = b.TinyUnified(cfg, 'shared', 11)
        la = b.gradients(a, cfg, batch, target, 2); lc = b.gradients(c, cfg, batch, target, 8)
        maximum = 0.
        for x, y in zip(a.parameters(), c.parameters()):
            if x.grad is None:
                assert y.grad is None
            else:
                maximum = max(maximum, float((x.grad-y.grad).abs().max()))
                torch.testing.assert_close(x.grad, y.grad, rtol=0, atol=2e-6)
        return {'micro2_loss': la, 'micro8_loss': lc, 'maximum_gradient_difference': maximum, 'optimizer_calls': 0}

    def recovery():
        common = ['--sharing','shared','--representation','full','--seed','11','--micro-batch','2']
        command('train-one', ['train',*common,'--updates','1','--output',str(output/'one')])
        command('resume-two', ['train',*common,'--updates','2','--resume',str(output/'one/step-000001.pt'),'--output',str(output/'resumed')])
        command('continuous-two', ['train',*common,'--updates','2','--output',str(output/'continuous')])
        one = b.read_checkpoint(output/'one/step-000001.pt',cfg)
        resumed = b.read_checkpoint(output/'resumed/step-000002.pt',cfg)
        continuous = b.read_checkpoint(output/'continuous/step-000002.pt',cfg)
        same_tree(resumed, continuous)
        corrupted = output/'deliberately-corrupted.pt'
        payload = bytearray((output/'one/step-000001.pt').read_bytes()); payload[100] ^= 1
        corrupted.write_bytes(payload)
        corrupted.with_suffix('.pt.sha256').write_text(b.sha(output/'one/step-000001.pt')+'\n',encoding='ascii')
        try: b.read_checkpoint(corrupted,cfg)
        except ValueError as e: assert 'SHA' in str(e)
        else: raise AssertionError('corruption accepted')
        bad_profile = {**one['profile'], 'micro_batch': 8}
        instance = b.TinyUnified(cfg,'shared',11)
        try: b.restore(output/'one/step-000001.pt',instance,b.optimizer(instance,cfg),cfg,bad_profile)
        except ValueError as e: assert 'profile' in str(e)
        else: raise AssertionError('profile mismatch accepted')
        actual = sum(json.loads((output/path/'completion.json').read_text())['optimizer_calls_this_run'] for path in ['one','resumed','continuous'])
        assert actual == 4
        return {'optimizer_calls': actual, 'same_model_optimizer_step_RNG_protocol': True, 'corruption_rejected': True,
                'microbatch_change_rejected': True, 'saved_update': 2, 'planned_full_updates': cfg['total_updates']}

    def sampling():
        command('sample-four', ['sample','--checkpoint',str(output/'continuous/step-000002.pt'),'--split','validation',
                               '--sampling-steps','2','--limit-per-task','1','--output',str(output/'sample')])
        predictions = material.read_lines(output/'sample/predictions.jsonl')
        metadata = json.loads((output/'sample/sample.json').read_text())
        metrics = json.loads((output/'sample/metrics.json').read_text())
        assert len(predictions) == 4 and all(p['status'] == 'ok' for p in predictions)
        assert metrics['requests'] == 672 and metrics['predictions_received'] == 4
        assert not metadata['complete_request_plan'] and metadata['sample_steps'] == 2
        raw_count = 0
        for row in predictions:
            if 'raw_file' in row:
                p = output/'sample'/row['raw_file']; assert b.sha(p) == row['raw_sha256']
                raw = torch.load(p,weights_only=True,map_location='cpu')['raw_RGB']
                assert raw.shape == (16,16,3) and torch.isfinite(raw).all()
                raw_count += 1
                assert material.valid_rgb(row['image'])
        assert raw_count == 3
        return {'requests_sampled':4,'full_denominator':672,'raw_images_saved':3,'diffusion_steps':2,
                'quality_claim':False,'statuses':[p['status'] for p in predictions]}

    def selection():
        def fake(q,g,e,mse):
            return {'tasks': {'Q':{'success_rate_all':q},'G':{'success_rate_all':g},'E':{'success_rate_all':e},
                              'R':{'mse_mean_given_format':mse}}}
        values = [b.selection_key(fake(.5,.6,.7,100),200), b.selection_key(fake(.6,.6,.6,200),400),
                  b.selection_key(fake(.6,.6,.6,100),600), b.selection_key(fake(.6,.6,.6,100),200)]
        assert max(range(4),key=lambda i:values[i]) == 3
        base = json.loads((output/'sample/sample.json').read_text())
        baseline = {**base,'complete_request_plan':True,'requests_selected':672,'sample_steps':32}
        cases = [('test',{'split':'test'}),('partial',{'complete_request_plan':False}),
                 ('steps',{'sample_steps':2}),('hash',{'predictions_sha256':'0'*64}),
                 ('profile',{'profile':{**base['profile'],'seed':29}})]
        rejected = []
        for name, change in cases:
            directory=output/('rejected-'+name);directory.mkdir()
            material.dump(directory/'sample.json',{**baseline,**change})
            for file in ['predictions.jsonl','metrics.json']:
                shutil.copyfile(output/'sample'/file,directory/file)
            try: b.load_candidate(directory,cfg)
            except ValueError as error: rejected.append({'case':name,'reason':str(error)})
            else: raise AssertionError('bad candidate accepted: '+name)
        assert len(rejected)==5
        return {'artificial_selection_keys':values,'chosen_artificial_index':3,'rejected':rejected,
                'full_trained_validation_selection_run':False}

    def mixed():
        command('mixed-two', ['mixed','--checkpoint',str(output/'continuous/step-000002.pt'),
                             '--sampling-steps','2','--output',str(output/'mixed')])
        result = json.loads((output/'mixed/mixed.json').read_text())
        images = {r['slot']:r for r in result['segments'] if r['kind']=='image'}
        texts = [r for r in result['segments'] if r['kind']=='text']
        assert len(images)==2 and len(texts)==8 and len(result['segments'])==10
        for text in texts:
            image=images[text['ref']]
            assert text['input_pixel_sha256']==material.pixel_hash(image['image'])==image['pixel_sha256']
            if not image['parsed']['valid']:
                assert text['truth'] is None and not text['correct']
        assert result['text_requests']==8 and result['correct_per_all_text_requests']==result['correct']/8
        return {'image_slots':2,'text_refs':8,'actual_generated_pixel_refs_match':True,
                'truth_available_observed':result['truth_available'],'quality_requirement':False,
                'autonomous_mixed_sequence_claim':False}

    for name, fn in [('B01_inputs',inputs),('B02_layout',layout),('B03_sharing',sharing),('B04_diffusion',diffusion),
                     ('B05_accumulation',accumulation),('B06_recovery',recovery),('B07_sampling',sampling),
                     ('B08_selection',selection),('B09_mixed',mixed)]:
        record(name,fn)
    report={'passed':all(r['passed'] for r in results),'groups':results,
            'scope':'finite B checks, no full training or pretrained model',
            'identities':[material.identity(p) for p in [__file__,b.SOURCE,b.CONFIG,material.__file__,b.HERE/'B_EXPERIMENT_DESIGN_V1.md']],
            'weights_downloaded':0,'GPU_used':False,'complete_training_runs':0}
    material.dump(output/'report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return report['passed']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    raise SystemExit(0 if run(args.output) else 1)
