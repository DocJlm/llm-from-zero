"""Original single-request sampler with contiguous, lossless little-endian RGB32F storage."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
import argparse
import json
import struct
import traceback

import b_cpu_preflight as pre
import b_select_complete_v1 as selector
import b_unified_experiment_v1 as b
import data_eval_v1 as d

check = pre.check


def identity(cfg):
    return dict(protocol=b.protocol(cfg), jobs_sha256=b.sha(pre.PLAN/'jobs.jsonl'),
                requests_sha256=b.sha(pre.LAB/cfg['data']/'requests.jsonl'),
                runner_sha256=b.sha(__file__), preflight_code_sha256=b.sha(pre.__file__),
                selector_sha256=b.sha(selector.__file__),
                addendum_sha256=b.sha(pre.LAB/'B_SELECTION_ADDENDUM_V1.md'))


def checkpoint(root, job, step):
    return root/'training'/job['job_id']/f'step-{step:06}.pt'


def sample(root, job, step, split, mode, cfg, scenes, requests):
    path = checkpoint(root, job, step)
    out = root/split/job['job_id']/(str(step) if split == 'validation' else mode)
    out.mkdir(parents=True, exist_ok=False)
    try:
        started = perf_counter()
        utc = pre.now()
        model, state = b.inference_model(path, cfg, 'cpu')
        check(state['profile'] == pre.profile(job) and state['next_step'] == step, 'wrong state')
        inputs = [r for r in requests if r['split'] == split]
        check(len(inputs) == 672, 'split size')
        predictions = []
        with (out/'raw.f32le').open('xb') as raw_file, (out/'predictions.jsonl').open('x', encoding='utf-8') as f:
            for r in inputs:
                try:
                    value, raw = b.predict_one(model, cfg, scenes, r, job['representation'], cfg['sample_steps'], mode)
                except Exception as error:
                    row = dict(request_id=r['request_id'], status='error', reason=repr(error))
                else:
                    row = dict(request_id=r['request_id'], status='ok', **value)
                    if raw is not None:
                        check(raw.shape == (16, 16, 3) and raw.dtype == b.torch.float32, 'unexpected RGB layout')
                        data = struct.pack('<768f', *raw.flatten().tolist())
                        row.update(raw_file=Path(raw_file.name).name,
                                   raw_offset_bytes=raw_file.tell(), raw_sha256=sha256(data).hexdigest())
                        raw_file.write(data)
                f.write(json.dumps(row, allow_nan=False)+'\n')
                predictions.append(row)
        metrics = d.evaluate(scenes, requests, predictions, split)
        d.dump(out/'metrics.json', metrics)
        meta = dict(**identity(cfg), profile=state['profile'], inference_device='cpu',
                    checkpoint=path.as_posix(), checkpoint_sha256=b.sha(path), next_step=step, split=split,
                    sample_steps=cfg['sample_steps'], sample_seed=cfg['sample_seed'], condition_mode=mode,
                    complete_request_plan=True, requests_selected=len(inputs),
                    predictions_sha256=b.sha(out/'predictions.jsonl'), metrics_sha256=b.sha(out/'metrics.json'),
                    raw_sha256=b.sha(out/'raw.f32le'), raw_record='16x16x3 RGB, row-major, little-endian float32',
                    utc_start=utc, utc_end=pre.now(), elapsed_seconds=perf_counter()-started,
                    process_memory=pre.memory())
        if split == 'test':
            meta['selection_sha256'] = b.sha(root/'selection.json')
        d.dump(out/'sample.json', meta)
        print(job['job_id'], step, split, mode, round(meta['elapsed_seconds'], 2), flush=True)
    except Exception:
        d.dump(out/'failure.json', dict(error=traceback.format_exc(), utc=pre.now()))
        raise


def freeze(root, cfg, jobs):
    check(not (root/'selection.json').exists() and not (root/'test').exists(), 'new selection required')
    chosen = {}
    for name, job in jobs.items():
        scores = []
        for step in job['validation_checkpoints']:
            folder = root/'validation'/name/str(step)
            m, report = b.load_candidate(folder, cfg)
            check(all(m[k] == v for k, v in identity(cfg).items()), 'mixed candidate protocols')
            check(m['inference_device'] == 'cpu' and m['profile'] == pre.profile(job)
                  and m['next_step'] == step and m['checkpoint'] == checkpoint(root, job, step).as_posix()
                  and m['raw_sha256'] == b.sha(folder/'raw.f32le'), 'candidate binding')
            scores.append(dict(step=step, key=selector.eligible_key(report, step),
                               sample_sha256=b.sha(folder/'sample.json'), checkpoint_sha256=m['checkpoint_sha256'],
                               successes={k: report['tasks'][k]['successes'] for k in b.TASKS}))
        check([x['step'] for x in scores] == list(range(200, 2001, 200)), 'validation schedule')
        chosen[name] = dict(profile=pre.profile(job), candidates=scores, chosen=max(scores, key=lambda x: x['key']))
    d.dump(root/'selection.json', dict(**identity(cfg), jobs=chosen, utc_frozen=pre.now(),
                                       rule=cfg['selection'], required_scored_R=96))
    print('selection', b.sha(root/'selection.json'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('stage', choices=['validation', 'freeze', 'test'])
    parser.add_argument('name', nargs='?')
    parser.add_argument('--selection-sha256')
    args = parser.parse_args()
    root = args.root
    cfg, scenes, requests, jobs = pre.inputs()
    if args.stage == 'freeze':
        try:
            freeze(root, cfg, jobs)
        except Exception:
            with (root/'selection-errors.jsonl').open('a', encoding='utf-8') as f:
                f.write(json.dumps(dict(utc=pre.now(), error=traceback.format_exc()))+'\n')
            raise
        return
    job = jobs[args.name]
    tr = root/'training'/args.name
    check(pre.read(tr/'completion.json')['full_planned_training'], 'incomplete training')
    receipt = pre.read(tr/'receipt.json')
    for file, sha in receipt['files'].items():
        check(b.sha(tr/file) == sha, file)
    if args.stage == 'validation':
        for step in job['validation_checkpoints']:
            sample(root, job, step, 'validation', 'full', cfg, scenes, requests)
        return
    selection = root/'selection.json'
    check(b.sha(selection) == args.selection_sha256, 'selection lock')
    lock = pre.read(selection)
    check(all(lock[k] == v for k, v in identity(cfg).items()) and set(lock['jobs']) == set(jobs), 'selection drift')
    winner = lock['jobs'][args.name]['chosen']
    step = winner['step']
    path = checkpoint(root, job, step)
    check(b.sha(path) == winner['checkpoint_sha256'], 'winner changed')
    for mode in ['full', *job['condition_ablation_modes']]:
        sample(root, job, step, 'test', mode, cfg, scenes, requests)
    out = root/'test'/args.name/'mixed'
    out.mkdir()
    try:
        b.mixed(SimpleNamespace(checkpoint=path, device='cpu', sampling_steps=cfg['sample_steps']), cfg, scenes, out)
        d.dump(out/'receipt.json', dict(utc_end=pre.now(), selection_sha256=args.selection_sha256,
                                        files={p.name: b.sha(p) for p in sorted(out.iterdir())}))
    except Exception:
        d.dump(out/'failure.json', dict(error=traceback.format_exc(), utc=pre.now()))
        raise


if __name__ == '__main__':
    main()
