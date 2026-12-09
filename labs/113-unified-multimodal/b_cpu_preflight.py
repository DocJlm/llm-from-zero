"""Check the frozen Lab113 CPU inputs. The timing probe never emits training weights."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from time import perf_counter
import argparse
import json
import sys

import b_unified_experiment_v1 as b
import data_eval_v1 as d
import torch

LAB = b.HERE
ROOT = LAB.parents[1]
PLAN = LAB/'results/b-plan-v1'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def now():
    return datetime.now(timezone.utc).isoformat()


def memory():
    if sys.platform != 'win32':
        return None
    sys.path.insert(0, str(ROOT/'labs/110-diffusion-transformer'))
    from d_cpu_environment import memory as windows_memory
    return windows_memory()


def inputs():
    b.configure('cpu')
    cfg, scenes, requests = b.setup()
    plan = read(PLAN/'plan.json')
    check(plan['protocol'] == b.protocol(cfg), 'version or source drift')
    check(plan['jobs_sha256'] == b.sha(PLAN/'jobs.jsonl'), 'jobs changed')
    jobs = d.read_lines(PLAN/'jobs.jsonl')
    expected = {f'{s}-{r}-seed{k}' for s in cfg['sharing'] for r in cfg['representation']
                for k in cfg['training_seeds']}
    check(len(jobs) == 12 and {j['job_id'] for j in jobs} == expected, 'job coverage')
    for j in jobs:
        check(j['job_id'] == "{sharing}-{representation}-seed{seed}".format(**j)
              and j['validation_checkpoints'] == list(range(200, 2001, 200))
              and (j['planned_updates'], j['global_batch'], j['micro_batch']) == (2000, 8, 2)
              and j['condition_ablation_modes'] == ['no_image', 'no_text'], 'job mismatch')
    check(Counter(r['split'] for r in requests) == dict(train=2688, validation=672, test=672),
          'split counts')
    return cfg, scenes, requests, {j['job_id']: j for j in jobs}


def profile(job):
    return dict(device='cpu', **{k: job[k] for k in ('sharing', 'representation', 'seed', 'micro_batch')})


def controls(scenes, requests):
    oracle = LAB/'results/data-eval-first-v1/oracle-predictions.jsonl'
    records = d.read_lines(oracle)
    preds = {p['request_id']: p for p in records}
    val = [r for r in requests if r['split'] == 'validation']
    report = d.evaluate(scenes, requests, records, 'validation')
    check(sum(report['tasks'][t]['successes'] for t in b.TASKS) == len(val) == 672, 'oracle errors')
    order = dict(zip(d.SEEDS, ['dim', 'bright', 'dim', 'bright'], strict=True))
    check(all(d.parse_square(preds[r['request_id']]['image'])['brightness'] == order[r['sample_seed']]
              for r in val if r['task'] == 'G'), 'index alternation')
    edges = []
    for task, delta, success in [('G', 39, True), ('G', 40, False), ('E', 2, True), ('E', 3, False)]:
        r = next(r for r in val if r['task'] == task)
        p = deepcopy(preds[r['request_id']])
        p['image'][0][0][0] += delta
        row = next(v for v in d.evaluate(scenes, requests, [p], 'validation')['rows']
                   if v['request_id'] == p['request_id'])
        check(row['success'] == success and row['format_valid'], 'pixel boundary')
        edges.append(dict(red_increment_at_0_0=delta, row=row))
    counts = Counter()
    for s in scenes.values():
        if s['brightness'] != 'dim':
            continue
        pair = [d.render(s), d.render(scenes[d.scene_id(dict(s, brightness='bright'))])]
        for rep in ('full', 'brightness_blind'):
            a, c = [b.source_pixels(img, rep) for img in pair]
            check(torch.equal(a, c) == (rep == 'brightness_blind'), 'pair representation')
        counts[s['split']] += 1
    check(counts == dict(train=192, validation=48, test=48), 'pair coverage')
    return dict(oracle_sha256=b.sha(oracle), oracle_successes=672, generation_seed_to_brightness=order,
                one_pixel_variants=edges, pairs_distinct_full_equal_blind=counts)


def main(path):
    check(not path.exists(), 'choose a new output file')
    cfg, scenes, requests, jobs = inputs()
    results = controls(scenes, requests)
    p = profile(jobs['shared-full-seed11'])
    model = b.TinyUnified(cfg, p['sharing'], p['seed'])
    opt = b.optimizer(model, cfg)
    timings = {k: {task: [] for task in b.TASKS} for k in ['update', 'validation']}
    for i in range(20):
        start = perf_counter()
        row = b.update(model, opt, cfg, requests, scenes, p, i)
        timings['update'][row['task']].append(perf_counter()-start)
    model.eval()
    for task in b.TASKS:
        for r in [r for r in requests if r['task'] == task and r['split'] == 'validation'][:5]:
            start = perf_counter()
            b.predict_one(model, cfg, scenes, r, 'full', cfg['sample_steps'])
            timings['validation'][task].append(perf_counter()-start)
    tr, v = ({k: median(x[1:]) for k, x in group.items()} for group in timings.values())
    estimate = dict(updates=6000*sum(tr.values()),
                    validation_test_ablations=156*(384*v['Q']+96*(v['R']+v['G']+v['E'])),
                    mixed=12*(2*v['G']+8*v['Q']))
    out = dict(probe_only=True, utc_end=now(), profile=p, protocol=b.protocol(cfg),
               jobs_sha256=b.sha(PLAN/'jobs.jsonl'), probe_sha256=b.sha(__file__), controls=results,
               cpu_threads=torch.get_num_threads(), seconds_including_first_call=timings,
               extrapolated_serial_seconds_excluding_io_from_medians_after_first=estimate,
               memory=memory())
    path.parent.mkdir(parents=True, exist_ok=True)
    d.dump(path, out)
    print(estimate, out['memory'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    main(parser.parse_args().path)
