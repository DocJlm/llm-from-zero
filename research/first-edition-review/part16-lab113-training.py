"""Independently reconstruct all 192,000 sampled IDs, inspect Adam clocks and recovery states."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import math
import sys

import torch

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent/'part16-lab113'
LAB = ROOT/'labs/113-unified-multimodal'
sys.path.insert(0, str(LAB))
import b_cpu_preflight as pre
import b_unified_experiment_v1 as b
import data_eval_v1 as d

check = pre.check


def same(a, c):
    if type(a) is not type(c):
        return False
    if isinstance(a, torch.Tensor):
        return (a.dtype == c.dtype and a.shape == c.shape and
                torch.equal(a.contiguous().reshape(-1).view(torch.uint8),
                            c.contiguous().reshape(-1).view(torch.uint8)))
    if isinstance(a, dict):
        return a.keys() == c.keys() and all(same(a[k], c[k]) for k in a)
    if isinstance(a, (tuple, list)):
        return len(a) == len(c) and all(same(x, y) for x, y in zip(a, c))
    return a == c


def inspect_state(path, cfg, profile, n):
    state = b.read_checkpoint(path, cfg)
    check(state['profile'] == profile and state['next_step'] == n, 'checkpoint identity')
    opt = state['optimizer']
    group, = opt['param_groups']
    check(group['params'] == list(range(len(state['model']))) and group['lr'] == cfg['learning_rate']
          and group['weight_decay'] == cfg['weight_decay'] and list(group['betas']) == cfg['betas'],
          'Adam settings')
    clocks = Counter()
    for i, (name, w) in enumerate(state['model'].items()):
        _, core, module, *_ = name.split('.')
        tasks = 'QRGE' if core == 'shared' else core
        used = ('Q' if module == 'text_head' else 'RGE' if module in ('time', 'image_head') else 'QRGE')
        ticks = n//4 * len(set(tasks).intersection(used))
        clocks[str(ticks)] += 1
        check(w.dtype == torch.float32 and torch.isfinite(w).all().item(), 'weights')
        item = opt['state'].get(i)
        if not ticks:
            check(item is None, 'unused parameter has state')
        else:
            check(item['step'].item() == ticks, 'wrong number of updates for '+name)
            for field in ('exp_avg', 'exp_avg_sq'):
                v = item[field]
                check(v.shape == w.shape and v.dtype == w.dtype and torch.isfinite(v).all().item(), field)
    check(len(opt['state']) == len(state['model'])-clocks['0'], 'Adam coverage')
    return dict(sha256=b.sha(path), tensors_by_adam_step=dict(clocks), next_step=n)


def verify_files(folder):
    record = pre.read(folder/'receipt.json')
    check(record['runner_sha256'] == b.sha(LAB/'b_cpu_train.py') and record['threads'] == 1 and
          record['preflight_sha256'] == b.sha(BASE/'preflight.json'), 'runner')
    for k, value in record['files'].items():
        check(b.sha(folder/k) == value, k)
    return record


def without_clock(rows):
    return [{k: v for k, v in r.items() if k != 'elapsed_seconds_this_update'} for r in rows]


def main():
    cfg, _, req, jobs = pre.inputs()
    pools = {task: [r['request_id'] for r in req if r['task'] == task and r['split'] == 'train'] for task in 'QRGE'}
    results = {}
    for name, job in jobs.items():
        loc = BASE/'training'/name
        profile = pre.profile(job)
        receipt = verify_files(loc)
        run = pre.read(loc/'run.json')
        check(run['profile'] == profile and run['protocol'] == b.protocol(cfg)
              and run['start_update'] == 0 and run['target_updates'] == 2000, 'run')
        rows = d.read_lines(loc/'updates.jsonl')
        check(len(rows) == 2000 and pre.read(loc/'completion.json')['optimizer_calls_this_run'] == 2000, 'length')
        by_task = {t: [] for t in 'QRGE'}
        for i, row in enumerate(rows):
            task = 'QRGE'[i % 4]
            pool = pools[task]
            encoded = json.dumps(['train', job['seed'], i]).encode()
            seed = int.from_bytes(sha256(encoded).digest()[:8], 'big') % (2**63-1)
            idx = torch.randint(len(pool), (8,), generator=torch.Generator().manual_seed(seed))
            ids = [pool[j] for j in idx.tolist()]
            check(row['step'] == i+1 and row['task'] == task and row['request_ids'] == ids, 'draw mismatch')
            check(all(math.isfinite(row[k]) and row[k] >= 0 for k in ('loss','pre_clip_norm')), 'nonfinite step')
            by_task[task].extend(ids)
        checkpoints = [inspect_state(loc/f'step-{s:06}.pt', cfg, profile, s) for s in range(200, 2001, 200)]
        result = dict(training_receipt=b.sha(loc/'receipt.json'), seconds_in_train=receipt['seconds_in_train'],
                      parameters=run['parameters'], checked_steps=len(rows), checkpoints=checkpoints,
                      tasks={k: dict(presentations=len(v), unique_requests=len(set(v)),
                                     train_pool=len(pools[k])) for k, v in by_task.items()})
        if name in ['shared-full-seed11', 'separate-brightness_blind-seed47']:
            rec = BASE/'recovery'/name
            check(verify_files(rec)['parent_sha256'] == checkpoints[0]['sha256'], 'resume parent')
            check(pre.read(rec/'run.json')['start_update'] == 200 and
                  without_clock(d.read_lines(rec/'updates.jsonl')) == without_clock(rows[200:400]), 'replayed logs')
            check(same(*(b.read_checkpoint(p/'step-000400.pt', cfg) for p in [rec, loc])), 'state mismatch')
            result['recovery'] = dict(receipt=b.sha(rec/'receipt.json'), start=200, end=400,
                                      all_steps_equal_except_elapsed=True, entire_state_bitwise_equal=True)
        results[name] = result
    out = dict(audit_sha256=b.sha(__file__), jobs=results, training_updates=24000,
               replay_updates_outside_plan=400, checkpoint_count=120, presentations_checked=192000)
    d.dump(BASE/'training-audit.json', out)
    print(len(results), 'jobs checked')


if __name__ == '__main__':
    main()
