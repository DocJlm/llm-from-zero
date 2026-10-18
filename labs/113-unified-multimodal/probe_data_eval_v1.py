"""Finite verification of Lab113 data, metrics and reduction algebra; no training."""
from pathlib import Path
from collections import Counter
import argparse
import copy
import hashlib
import itertools
import json
import math
import platform
import subprocess
import sys
import traceback
import torch
import data_eval_v1 as lab


def independent_pixels(scene):
    # Deliberately use a separate whole-image loop and fixed tables.
    colors = {'red': [200, 40, 40], 'green': [40, 200, 40], 'blue': [40, 40, 200]}
    boxes = {'top_left': (2, 2), 'top_right': (10, 2), 'bottom_left': (2, 10), 'bottom_right': (10, 10)}
    left, top = boxes[scene['position']]
    raw = bytearray()
    for y in range(16):
        for x in range(16):
            for channel in range(3):
                if left <= x < left+4 and top <= y < top+4:
                    numerator, denominator = (1, 2) if scene['brightness'] == 'dim' else (1, 1)
                    if scene['pattern'] == 'checker' and (x-left+y-top) % 2 == 1:
                        numerator *= 3
                        denominator *= 4
                    value = colors[scene['color']][channel]*numerator//denominator
                else:
                    value = 8+2*scene['family']
                raw.append(value)
    return bytes(raw)


def run(data, output):
    output.mkdir(parents=True, exist_ok=False)
    scenes, requests = lab.load_data(data)
    results = []
    oracle = []
    for r in requests:
        if r['split'] != 'validation':
            continue
        row = {'request_id': r['request_id'], 'status': 'ok'}
        if r['task'] == 'Q':
            row['answer'] = r['target']['answer']
        elif r['task'] in ['R', 'E']:
            row['image'] = lab.render(scenes[r['target']['scene_id']])
        else:
            s = dict(family=8, brightness=['dim', 'bright'][lab.SEEDS.index(r['sample_seed']) % 2], **r['input']['condition'])
            row['image'] = lab.render(s)
        oracle.append(row)
    lab.dump_lines(output/'oracle-predictions.jsonl', oracle)

    def record(name, fn):
        try:
            results.append({'name': name, 'passed': True, 'observed': fn()})
        except Exception:
            results.append({'name': name, 'passed': False, 'error': traceback.format_exc()})

    def data_groups():
        assert len(scenes) == 576 and len(requests) == 4032
        assert Counter(s['split'] for s in scenes.values()) == {'train': 384, 'validation': 96, 'test': 96}
        assert Counter(r['split'] for r in requests) == {'train': 2688, 'validation': 672, 'test': 672}
        hashes = {split: set() for split in ['train', 'validation', 'test']}
        for s in scenes.values():
            raw = independent_pixels(s)
            assert hashlib.sha256(raw).hexdigest() == s['pixel_sha256']
            assert raw == bytes(lab.flatten(lab.render(s)))
            hashes[s['split']].add(s['pixel_sha256'])
        for a, b in itertools.combinations(hashes, 2):
            assert not hashes[a] & hashes[b]
        for family in range(12):
            group = [s for s in scenes.values() if s['family'] == family]
            for key, count in [('color', 16), ('brightness', 24), ('position', 12), ('pattern', 24)]:
                assert set(Counter(s[key] for s in group).values()) == {count}
        for r in requests:
            for key in [r['input'].get('image_scene_id'), r['target'].get('scene_id')]:
                if key is not None:
                    assert scenes[key]['split'] == r['split']
        return {'independently_rebuilt_images': 576, 'requests': 4032,
                'cross_split_pixel_intersections': [0, 0, 0], 'all_derived_targets_within_split': True}

    def representation():
        s = dict(family=0, color='red', position='top_left', pattern='solid')
        a, b = lab.render({**s, 'brightness': 'dim'}), lab.render({**s, 'brightness': 'bright'})
        mean = [[[((a[y][x][c]+b[y][x][c])/2) for c in range(3)] for x in range(16)] for y in range(16)]
        errors = [lab.mse(mean, target) for target in [a, b]]
        assert errors == [56.25, 56.25]
        assert lab.mse(a, a) == 0
        # 288 coarse equivalence classes, all of cardinality two.
        counts = Counter((x['family'], x['color'], x['position'], x['pattern']) for x in scenes.values())
        assert len(counts) == 288 and set(counts.values()) == {2}
        return {'coarse_classes': len(counts), 'members_each': 2, 'identity_upper_bound': .5,
                'solid_red_conditional_mean_MSE_RGB': errors}

    def metrics_oracle():
        command = [sys.executable, '-X', 'utf8', str(lab.HERE/'data_eval_v1.py'), 'evaluate', '--data', str(data),
                   '--predictions', str(output/'oracle-predictions.jsonl'), '--split', 'validation', '--output', str(output/'oracle-evaluation')]
        completed = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
        (output/'oracle-cli.log').write_text(completed.stdout+completed.stderr, encoding='utf-8')
        assert completed.returncode == 0, completed.stderr
        report = json.loads((output/'oracle-evaluation/report.json').read_text(encoding='utf-8'))
        assert report['requests'] == 672
        for task in ['Q', 'R', 'E', 'G']:
            assert report['tasks'][task]['success_rate_all'] == 1
        assert report['tasks']['R']['mse_mean_given_format'] == 0
        modified = copy.deepcopy(oracle)
        request_map = {r['request_id']: r for r in requests}
        for prediction in modified:
            r = request_map[prediction['request_id']]
            if r['task'] == 'E':
                prediction['image'] = lab.render(scenes[r['input']['image_scene_id']])
        copy_result = lab.evaluate(scenes, requests, modified, 'validation')
        assert copy_result['tasks']['E']['success_rate_all'] == 0
        assert all(r['outside_max_RGB'] == 0 for r in copy_result['rows'] if r['task'] == 'E')
        lab.dump(output/'copy-input-edit-evaluation.json', copy_result)
        s = dict(family=0, color='red', position='top_left', pattern='solid', brightness='bright')
        original = lab.render(s)
        edited = lab.render({**s, 'brightness': 'dim'})
        background = [[[8, 8, 8] for x in range(16)] for y in range(16)]
        assert lab.mse(original, edited) == 225
        assert math.isclose(lab.mse(original, background), 2432/3, rel_tol=0, abs_tol=1e-10)
        assert not lab.parse_square(background)['valid']
        return {'reference_control_success': {k: report['tasks'][k]['success_rate_all'] for k in ['Q','R','E','G']},
                'copy_input_edit_success': 0, 'copy_edit_MSE_RGB': 225, 'background_MSE_RGB': 2432/3,
                'background_pixel_match_fraction': 240/256, 'model_predictions': False}

    def coverage_rejections():
        q = [r for r in requests if r['split'] == 'validation' and r['task'] == 'Q'][:4]
        preds = [{'request_id': q[0]['request_id'], 'status': 'ok', 'answer': q[0]['target']['answer']},
                 {'request_id': q[1]['request_id'], 'status': 'ok', 'answer': 'wrong'},
                 {'request_id': q[2]['request_id'], 'status': 'error', 'reason': 'controlled failure'}]
        result = lab.evaluate(scenes, q, preds, 'validation')
        assert result['tasks']['Q']['success_rate_all'] == .25
        assert result['tasks']['Q']['success_rate_given_format'] == .5
        rejected = 0
        train_id = next(r['request_id'] for r in requests if r['split'] == 'train')
        for bad in [preds+[preds[0]], [{'request_id': 'unknown', 'status': 'error'}], [{'request_id': train_id, 'status': 'error'}]]:
            try:
                lab.evaluate(scenes, requests, bad, 'validation')
            except ValueError:
                rejected += 1
            else:
                raise AssertionError('invalid identifier accepted')
        r = next(r for r in requests if r['split'] == 'validation' and r['task'] == 'R')
        image = lab.render(scenes[r['target']['scene_id']])
        malformed = [None, image[:15], copy.deepcopy(image), copy.deepcopy(image)]
        malformed[2][0][0][0] = float('nan')
        malformed[3][0][0][0] = 8.0
        for value in malformed:
            result = lab.evaluate(scenes, [r], [{'request_id': r['request_id'], 'status': 'ok', 'image': value}], 'validation')
            assert result['tasks']['R']['format_valid'] == 0 and result['tasks']['R']['mse_mean_given_format'] is None
        return {'all_request_accuracy': .25, 'given_format_accuracy': .5, 'rejected_ID_cases': rejected,
                'invalid_image_cases': len(malformed)}

    def grouping():
        report = lab.evaluate(scenes, requests, oracle, 'validation')
        assert len(report['generation_conditions']) == 24
        assert all(v['requests'] == 4 and v['brightness_coverage'] == 2 and v['bright_frequency_given_valid'] == .5
                   for v in report['generation_conditions'].values())
        g_ids = {r['request_id'] for r in requests if r['task'] == 'G' and r['split'] == 'validation'}
        one_missing = [p for p in oracle if p['request_id'] != sorted(g_ids)[0]]
        result = lab.evaluate(scenes, requests, one_missing, 'validation')
        assert result['tasks']['G']['requests'] == 96 and result['tasks']['G']['successes'] == 95
        all_missing = lab.evaluate(scenes, requests, [p for p in oracle if p['request_id'] not in g_ids], 'validation')
        assert all(v['bright_frequency_given_valid'] is None for v in all_missing['generation_conditions'].values())
        return {'generation_conditions': 24, 'requests': 96, 'one_missing_legal_rate': 95/96,
                'all_missing_brightness_frequency': None}

    def gradients():
        torch.set_num_threads(1)
        theta = torch.tensor(.2, dtype=torch.float64, requires_grad=True)
        targets = torch.tensor([1., -1., -1., -1.], dtype=torch.float64)
        global_mean = ((theta-targets)**2).mean()
        local0, local1 = (theta-targets[0])**2, ((theta-targets[1:])**2).mean()
        expected = torch.autograd.grad(global_mean, theta, retain_graph=True)[0]
        corrected = torch.autograd.grad(((2*1/4)*local0+(2*3/4)*local1)/2, theta, retain_graph=True)[0]
        wrong = torch.autograd.grad((local0+local1)/2, theta, retain_graph=True)[0]
        assert torch.allclose(expected, corrected, rtol=0, atol=1e-12)
        assert math.isclose(expected.item(), 1.4) and math.isclose(wrong.item(), .4)
        empty = theta*0
        one_nonempty = torch.autograd.grad((empty+2*global_mean)/2, theta)[0]
        assert torch.equal(expected, one_nonempty)
        return {'global_mean_gradient': expected.item(), 'corrected_rank_mean': corrected.item(),
                'wrong_equal_rank_mean': wrong.item(), 'empty_rank_supported_algebraically': True,
                'all_empty_policy': 'skip_and_record', 'DDP_processes': 0, 'optimizer_calls': 0}

    def exposure():
        # Sum of six predeclared steps: one Q with coefficient 2, five G with coefficient .5.
        sequence = [('Q', 2.)]+[('G', .5)]*5
        contributions = {task: sum(weight for kind, weight in sequence if kind == task)/6 for task in ['Q', 'G']}
        assert math.isclose(contributions['Q'], 1/3) and math.isclose(contributions['G'], 5/12)
        # Identical lambda, different probability produces a different expectation.
        assert (.5*2) != (1/6*2)
        return {'steps': 6, 'task_counts': {'Q': 1, 'G': 5}, 'expected_weighted_coefficients': contributions}

    for name, function in [('data_groups', data_groups), ('representation_bound', representation),
                           ('metric_controls', metrics_oracle), ('coverage_rejections', coverage_rejections),
                           ('condition_grouping', grouping), ('global_denominators', gradients), ('task_exposure', exposure)]:
        record(name, function)
    report = {'passed': all(r['passed'] for r in results), 'groups': results,
              'scope': 'finite synthetic data, analytic controls and scalar autograd; no model or training',
              'python': platform.python_version(), 'torch': torch.__version__, 'device': 'cpu',
              'source_identities': [lab.identity(p) for p in [__file__, lab.__file__, lab.HERE/'DATA_AND_EVALUATION_V1.md', data/'manifest.json']],
              'model_runs': 0, 'optimizer_calls': 0, 'weights_downloaded': 0}
    lab.dump(output/'report.json', report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.data, args.output) else 1)
