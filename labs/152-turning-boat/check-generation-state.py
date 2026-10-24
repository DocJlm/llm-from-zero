from pathlib import Path
import argparse, json, shutil
import numpy as np
from PIL import Image
import torch
from protocol import write_json, file_sha
from runtime_data import Data
from model import BoatFlow
import checkpoint as ck
import generation

def run(data_root, runs, out):
    data_root, runs, out = Path(data_root).resolve(), Path(runs).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    ck.setup(152, 2)
    teacher = ck.load(runs/'train-text-continuous-v1/checkpoint.pt', 'training152-v1')
    active_root = runs/'generation-check-text-correct-v2/pause-step1'
    active = ck.load(active_root/'state.pt', 'generation152-v1')
    base = {k: ck.clone(v) for k, v in active.items() if k != 'payload_sha256'}
    s = generation.settings(152, 'correct', 'diagnostic', 2)
    data = Data(data_root, 'generate')
    model_key = next(iter(base['model']))
    mutations = []
    def add(name, operation):
        mutations.append((name, operation))
    add('kind', lambda x: x.update(kind='bad-kind'))
    add('source', lambda x: x.update(source_sha256='0'*64))
    add('plan', lambda x: x.update(plan_sha256='0'*64))
    add('runtime', lambda x: x['runtime'].update(threads=3))
    add('dataset', lambda x: x.update(dataset_sha256='0'*64))
    add('condition_settings', lambda x: x['settings'].update(condition='mirror'))
    add('seed_settings', lambda x: x['settings'].update(seed=167))
    add('arm', lambda x: x.update(arm='replace'))
    add('teacher_identity', lambda x: x.update(teacher_payload_sha256='0'*64))
    add('teacher_selection', lambda x: x['teacher_best_metrics'].update(step=999))
    add('config', lambda x: x['config'].update(height=64))
    add('model_nonfinite', lambda x: x['model'][model_key].fill_(float('inf')))
    add('model_digest', lambda x: x.update(model_sha256='0'*64))
    def other_model(x):
        x['model'][model_key].add_(.1)
        x['model_sha256'] = ck.identity(x['model'])
    add('different_model_with_consistent_digest', other_model)
    add('request_order', lambda x: x['requests'].reverse())
    add('request_cursor', lambda x: x.update(request_index=9))
    add('extra_completed', lambda x: x['completed'].append({}))
    add('sigma_length', lambda x: x.update(sigma=x['sigma'][:-1]))
    add('sigma_dtype', lambda x: x.update(sigma=x['sigma'].double()))
    add('sigma_value', lambda x: x['sigma'].__setitem__(0, .9))
    add('total_step', lambda x: x.update(total_steps=2))
    add('counter', lambda x: x['counters'].update(model_forwards=2))
    add('missing_active', lambda x: x.update(active=None))
    add('active_id', lambda x: x['active'].update(id=x['requests'][1]['id']))
    add('active_step', lambda x: x['active'].update(step=8))
    add('active_dtype', lambda x: x['active'].update(x=x['active']['x'].double()))
    add('active_shape', lambda x: x['active'].update(x=torch.zeros(1)))
    add('active_nonfinite', lambda x: x['active']['x'].fill_(float('nan')))
    add('active_digest', lambda x: x['active'].update(x_sha256='0'*64))
    add('initial_epsilon', lambda x: x['active']['epsilon'].add_(.1))
    add('request_generator_state', lambda x: x['active'].update(noise_generator_state=torch.zeros(2, dtype=torch.uint8)))
    add('request_seed', lambda x: x['active'].update(noise_seed=x['active']['noise_seed']+1))
    add('condition_tensor', lambda x: x['active']['condition'].zero_())
    add('original_pixels', lambda x: x['active']['original'].zero_())
    add('source_identity', lambda x: x['active'].update(source_sha256='0'*64))
    add('condition_identity', lambda x: x['active'].update(condition_sha256='0'*64))
    def changed_first(x):
        x['active']['x'][:, :, 0].add_(.1)
        x['active']['x_sha256'] = ck.identity(x['active']['x'])
    add('first_noise_changed_with_consistent_digest', changed_first)
    def zero_step_wrong_x(x):
        x['active']['step'] = x['total_steps'] = x['counters']['model_forwards'] = 0
        x['active']['x'] = x['active']['epsilon'].clone()
        x['active']['x'][:, :, 1:].add_(.2)
        x['active']['x_sha256'] = ck.identity(x['active']['x'])
    add('zero_step_not_initial_noise', zero_step_wrong_x)
    add('global_torch_rng', lambda x: x['rng'].update(torch=torch.zeros(1, dtype=torch.uint8)))
    add('numpy_rng', lambda x: x['rng']['numpy']['keys'].fill_(-1))
    rejected, file_cases = [], []
    bad = out/'bad-states'
    bad.mkdir()
    calls = {'model_forwards': 0}
    forward = BoatFlow.forward
    def forbidden_forward(*args, **kwargs):
        calls['model_forwards'] += 1
        raise AssertionError('bad-state checks must not invoke the model')
    BoatFlow.forward = forbidden_forward
    expected_errors = (ValueError, TypeError, RuntimeError, KeyError, IndexError, OSError)
    try:
        generation.validate_state(active, data, teacher, s, active_root)
        for name, operation in mutations:
            value = ck.clone(base)
            operation(value)
            path = bad/(name+'.pt')
            ck.save(path, value)
            try:
                loaded = ck.load(path, 'generation152-v1')
                generation.validate_state(loaded, data, teacher, s, active_root)
            except expected_errors as exc:
                rejected.append({'case': name, 'exception': type(exc).__name__, 'message': str(exc), 'file_sha256': file_sha(path)})
            else:
                raise AssertionError('bad generation state accepted: '+name)
        for name in ['broken_container', 'wrong_payload_seal']:
            path = bad/(name+'.pt')
            if name == 'broken_container':
                path.write_bytes(b'broken-local-generation-state')
            else:
                value = ck.clone(active)
                value['payload_sha256'] = '0'*64
                torch.save(value, path)
            try:
                ck.load(path, 'generation152-v1')
            except expected_errors as exc:
                rejected.append({'case': name, 'exception': type(exc).__name__, 'message': str(exc), 'file_sha256': file_sha(path)})
            else:
                raise AssertionError(name)

        main = runs/'generate-text-correct-v1'
        committed = ck.load(main/'checkpoints/step-000008.pt', 'generation152-v1')
        fixture = out/'committed-files'
        fixture.mkdir()
        record = committed['completed'][0]
        names = record['prediction']['frames']+[record['raw_file']]
        originals = {}
        for name in names:
            target = fixture/name
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = (main/name).read_bytes()
            target.write_bytes(raw)
            originals[name] = raw
        generation.validate_state(committed, data, teacher, s, fixture)
        frame_name = record['prediction']['frames'][1]
        raw_name = record['raw_file']
        for case in ['missing_png', 'wrong_png_mode', 'wrong_png_size', 'broken_raw_container', 'changed_raw_pixels']:
            value = ck.clone(committed)
            value.pop('payload_sha256')
            rec = value['completed'][0]
            frame_path, raw_path = fixture/frame_name, fixture/raw_name
            if case == 'missing_png':
                assert frame_path.resolve().is_relative_to(fixture.resolve())
                frame_path.unlink()
            elif case in ['wrong_png_mode', 'wrong_png_size']:
                with Image.open(frame_path) as im:
                    changed = im.convert('RGBA') if case == 'wrong_png_mode' else im.resize((31, 32))
                changed.save(frame_path, format='PNG')
                rec['prediction']['frame_sha256'][1] = file_sha(frame_path)
            elif case == 'broken_raw_container':
                raw_path.write_bytes(b'bad-raw-local-container')
                rec['raw_file_sha256'] = file_sha(raw_path)
            else:
                loaded = torch.load(raw_path, map_location='cpu', weights_only=True)
                with Image.open(frame_path) as im:
                    old_pixel = int(np.array(im)[0, 0, 0])
                loaded['pixels'][0, 0, 1, 0, 0] = 1. if old_pixel != 255 else 0.
                loaded['raw_sha256'] = ck.identity(loaded['pixels'])
                loaded['payload_sha256'] = ck.identity({k: v for k, v in loaded.items() if k != 'payload_sha256'})
                torch.save(loaded, raw_path)
                rec['raw_sha256'] = loaded['raw_sha256']
                rec['raw_file_sha256'] = file_sha(raw_path)
            try:
                generation.validate_state(value, data, teacher, s, fixture)
            except expected_errors as exc:
                file_cases.append({'case': case, 'exception': type(exc).__name__, 'message': str(exc)})
            else:
                raise AssertionError(case)
            finally:
                frame_path.write_bytes(originals[frame_name])
                raw_path.write_bytes(originals[raw_name])
        assert all((fixture/name).read_bytes() == raw for name, raw in originals.items())

        # Real input-file changes are tested only in owned partial fixtures.
        # No core input or original model output is modified.
        for condition in ['correct', 'mirror']:
            source_run = runs/f'generation-check-text-{condition}-v2/pause-step1'
            state = ck.load(source_run/'state.pt', 'generation152-v1')
            setting = generation.settings(152, condition, 'diagnostic', 2)
            row = state['requests'][0]
            source_fixture = out/('changed-input-'+condition)
            source_fixture.mkdir()
            for name in ['manifest.json', 'public/test.jsonl', row['source'], row['mirror']]:
                target = source_fixture/name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(data_root/name, target)
            generation.validate_state(state, Data(source_fixture, 'generate'), teacher, setting, source_run)
            name = row['source'] if condition == 'correct' else row['mirror']
            target = source_fixture/name
            before = target.read_bytes()
            with Image.open(target) as im:
                pixels = np.array(im)
            pixels[0, 0] = [1, 2, 3]
            Image.fromarray(pixels).save(target, format='PNG')
            try:
                generation.validate_state(state, Data(source_fixture, 'generate'), teacher, setting, source_run)
            except expected_errors as exc:
                file_cases.append({'case': 'changed_actual_'+condition+'_input', 'exception': type(exc).__name__, 'message': str(exc)})
            else:
                raise AssertionError('changed input accepted')
            finally:
                target.write_bytes(before)
        assert len(rejected) == len(mutations)+2 and len(file_cases) == 7 and calls['model_forwards'] == 0
        report = {'passed': True, 'malformed_state_rejections': len(rejected), 'state_rejections': rejected,
                  'actual_file_rejections': len(file_cases), 'file_cases': file_cases,
                  'fixture_bytes_restored': True, 'original_data_and_outputs_modified': False,
                  'neural_forwards': 0, 'optimizer_updates': 0,
                  'scope': 'Structural/provenance/integrity and owned file corruption tests; digests are not authentication against deliberate resealing'}
        write_json(out/'report.json', report)
        write_json(out/'read-audit.json', data.audit.events)
        print({k: report[k] for k in ['passed', 'malformed_state_rejections', 'actual_file_rejections', 'neural_forwards']})
    finally:
        BoatFlow.forward = forward

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--runs', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.data, args.runs, args.out)
