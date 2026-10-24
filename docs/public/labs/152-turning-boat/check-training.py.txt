from pathlib import Path
import argparse, copy, math, pickle
import torch
from protocol import write_json, file_sha
from runtime_data import Data
from model import BoatFlow
import checkpoint as ck
import training

def equal_tree(left, right):
    if isinstance(left, torch.Tensor):
        assert isinstance(right, torch.Tensor) and left.dtype == right.dtype and left.shape == right.shape and torch.equal(left, right)
        return 1
    assert type(left) is type(right)
    if isinstance(left, dict):
        assert set(left) == set(right)
        return sum(equal_tree(left[k], right[k]) for k in left)
    if isinstance(left, (tuple, list)):
        assert len(left) == len(right)
        return sum(equal_tree(a, b) for a, b in zip(left, right))
    assert left == right
    return 0

def run(data_root, runs, out):
    runs, out = Path(runs), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    ck.setup(152, 2)
    data, val = Data(data_root, 'train'), Data(data_root, 'val')
    ids = [r['id'] for r in data.public()]
    vids = [r['id'] for r in val.selected('diagnostic')]
    digests = {split: data.index['public/'+split+'.jsonl']['sha256'] for split in ['train', 'val']}
    checks, comparisons, states = [], [], {}
    physical = {'train_forwards': 0, 'validation_forwards': 0, 'backwards': 0, 'optimizer_updates': 0}
    calls = {'entries': 0}
    original_forward = BoatFlow.forward
    def forbidden_forward(*args, **kwargs):
        calls['entries'] += 1
        raise AssertionError('state checking must not call the model')
    BoatFlow.forward = forbidden_forward
    def check(name, ok):
        assert bool(ok), name
        checks.append(name)
    try:
        initial_models = []
        for arm in ['text', 'replace', 'concat']:
            s = training.settings(arm, 152, 'diagnostic', 2)
            a = ck.load(runs/f'train-{arm}-continuous-v1/checkpoint.pt', 'training152-v1')
            b = ck.load(runs/f'train-{arm}-resumed-v1/checkpoint.pt', 'training152-v1')
            c = ck.load(runs/f'train-{arm}-first2-v1/checkpoint.pt', 'training152-v1')
            for value in [a, b, c]:
                training.validate_state(value, data.identity, s, ids, vids, digests)
            count = equal_tree(a, b)
            check(arm+'_complete_6_equals_2_plus_4', count > 0 and a['step'] == b['step'] == 6 and c['step'] == 2)
            for name in ['training-log.json', 'validation-history.json']:
                check(arm+'_'+name+'_identical', (runs/f'train-{arm}-continuous-v1'/name).read_bytes() == (runs/f'train-{arm}-resumed-v1'/name).read_bytes())
            first = ck.load(runs/f'train-{arm}-continuous-v1/checkpoints/step-000000.pt', 'training152-v1')
            initial_models.append(first['model_sha256'])
            comparisons.append({'arm': arm, 'tensor_leaves_compared': count, 'payload_sha256': a['payload_sha256'],
                                'best_step': a['best']['metrics']['step'], 'best_strict_success': a['best']['metrics']['strict_success'],
                                'optimizer_parameter_tensors': len(a['optimizer']['state'])})
            states[arm] = a
            for label in ['continuous', 'first2', 'resumed']:
                import json
                summary = json.loads((runs/f'train-{arm}-{label}-v1/summary.json').read_bytes())
                for key in physical:
                    physical[key] += summary['physical_counters'][key]
        check('same_initial_weights_across_arms', len(set(initial_models)) == 1)
        for step in range(6):
            draw = [(states[arm]['training_log'][step]['ids'], states[arm]['training_log'][step]['noise_sha256'],
                     states[arm]['training_log'][step]['time_sha256']) for arm in states]
            check(f'paired_draws_step_{step+1}', draw[0] == draw[1] == draw[2])
        check('different_learned_parameters_between_arms', len({v['model_sha256'] for v in states.values()}) == 3)
        check('physical_run_budget_exact', physical == {'train_forwards': 144, 'validation_forwards': 768, 'backwards': 144, 'optimizer_updates': 36})
        base = {k: ck.clone(v) for k, v in states['text'].items() if k != 'payload_sha256'}
        key = next(iter(base['model']))
        pid = next(iter(base['optimizer']['state']))
        mutations = []
        def add(name, operation):
            mutations.append((name, operation))
        add('kind', lambda x: x.update(kind='other-kind'))
        add('source', lambda x: x.update(source_sha256='0'*64))
        add('plan', lambda x: x.update(plan_sha256='0'*64))
        add('runtime', lambda x: x['runtime'].update(threads=3))
        add('dataset', lambda x: x.update(dataset_sha256='0'*64))
        add('config', lambda x: x['config'].update(height=64))
        add('seed', lambda x: x['settings'].update(seed=167))
        add('arm', lambda x: x['settings'].update(arm='replace'))
        add('budget', lambda x: x['settings'].update(updates=7))
        add('step', lambda x: x.update(step=-1))
        add('missing_optimizer', lambda x: x.pop('optimizer'))
        add('missing_Adam_slot', lambda x: x['optimizer']['state'].pop(pid))
        add('Adam_dtype', lambda x: x['optimizer']['state'][pid].update(exp_avg=x['optimizer']['state'][pid]['exp_avg'].double()))
        add('Adam_shape', lambda x: x['optimizer']['state'][pid].update(exp_avg=torch.zeros(1)))
        add('Adam_nonfinite', lambda x: x['optimizer']['state'][pid]['exp_avg'].fill_(float('nan')))
        add('Adam_negative_variance', lambda x: x['optimizer']['state'][pid]['exp_avg_sq'].fill_(-1))
        add('Adam_step', lambda x: x['optimizer']['state'][pid].update(step=torch.tensor(5.)))
        add('optimizer_lr', lambda x: x['optimizer']['param_groups'][0].update(lr=.01))
        add('model_nonfinite', lambda x: x['model'][key].fill_(float('nan')))
        add('model_missing_key', lambda x: x['model'].pop(key))
        add('model_digest', lambda x: x.update(model_sha256='0'*64))
        add('best_model', lambda x: x['best']['model'][key].add_(1))
        add('best_selection', lambda x: x['best']['metrics'].update(step=999))
        add('validation_history', lambda x: x['validation_history'].pop())
        add('val_ids', lambda x: x['val_ids'].reverse())
        add('train_ids', lambda x: x['train_ids'].__setitem__(0, x['train_ids'][1]))
        add('sampler_cursor', lambda x: x['sampler'].update(position=x['sampler']['position']+1))
        def swap_order(x):
            order = x['sampler']['order']
            order[0], order[1] = order[1], order[0]
        add('sampler_order', swap_order)
        add('generator_dtype', lambda x: x['generators'].update(noise=x['generators']['noise'].long()))
        add('missing_time_generator', lambda x: x['generators'].pop('time'))
        add('global_torch_rng_shape', lambda x: x['rng'].update(torch=torch.zeros(2, dtype=torch.uint8)))
        add('numpy_rng_shape', lambda x: x['rng']['numpy'].update(keys=x['rng']['numpy']['keys'][:-1]))
        add('python_rng', lambda x: x['rng'].update(python=(0,)))
        add('pending_microbatch', lambda x: x['accumulation'].update(pending_microbatches=1))
        add('counter', lambda x: x['counters'].update(backwards=25))
        add('loss_denominator', lambda x: x['training_log'][-1].update(denominator=0.))
        add('foreign_train_request', lambda x: x['training_log'][-1]['ids'].__setitem__(0, 'not-a-training-id'))
        add('public_manifest_binding', lambda x: x['public_file_sha256'].update(train='0'*64))
        rejected = []
        bad_dir = out/'bad-states'
        bad_dir.mkdir()
        for name, operation in mutations:
            value = ck.clone(base)
            operation(value)
            path = bad_dir/(name+'.pt')
            ck.save(path, value)
            try:
                loaded = ck.load(path, 'training152-v1')
                training.validate_state(loaded, data.identity, base['settings'], ids, vids, digests)
            except (ValueError, TypeError, RuntimeError, KeyError, IndexError) as exc:
                rejected.append({'case': name, 'exception': type(exc).__name__, 'message': str(exc), 'file_sha256': file_sha(path)})
            else:
                raise AssertionError('bad training state accepted: '+name)
        for name in ['truncated_container', 'wrong_payload_seal']:
            path = bad_dir/(name+'.pt')
            if name == 'truncated_container':
                path.write_bytes(b'broken-local-test-container')
            else:
                value = ck.clone(states['text'])
                value['payload_sha256'] = '0'*64
                torch.save(value, path)
            try:
                ck.load(path, 'training152-v1')
            except (ValueError, TypeError, RuntimeError, KeyError, IndexError) as exc:
                rejected.append({'case': name, 'exception': type(exc).__name__, 'message': str(exc), 'file_sha256': file_sha(path)})
            else:
                raise AssertionError(name)
        check('all_bad_state_cases_rejected', len(rejected) == len(mutations)+2)
        check('no_model_forward_during_state_checks', calls['entries'] == 0)
        report = {'passed': True, 'checks': len(checks), 'check_names': checks, 'state_comparisons': comparisons,
                  'bad_state_rejections': len(rejected), 'rejections': rejected, 'physical_training_runs': physical,
                  'neural_forwards_in_this_checker': calls['entries'], 'optimizer_updates_in_this_checker': 0,
                  'longest_training_run_updates': 6, 'full_learning_completed': False}
        write_json(out/'report.json', report)
        write_json(out/'read-audit.json', {'train': data.audit.events, 'val': val.audit.events})
        print({k: report[k] for k in ['passed', 'checks', 'bad_state_rejections', 'physical_training_runs', 'neural_forwards_in_this_checker']})
    finally:
        BoatFlow.forward = original_forward

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--runs', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.data, args.runs, args.out)
