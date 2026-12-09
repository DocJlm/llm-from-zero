"""Post-selection diagnostics only. No threshold, sampler or checkpoint changes."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import struct
import sys

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = HERE/'part16-lab113'
LAB = ROOT/'labs/113-unified-multimodal'
sys.path.insert(0, str(LAB))
import b_cpu_preflight as pre
import b_unified_experiment_v1 as b
import check_outputs as check
import data_eval_v1 as d

require = pre.check
read = pre.read


def rgb_stats(z):
    rgb = (b.unpatchify(z[0])+1)*127.5
    return dict(min_RGB=rgb.min().item(), max_RGB=rgb.max().item(),
                below_zero=int((rgb < 0).sum()), above_255=int((rgb > 255).sum()))


@torch.no_grad()
def trace(cfg, scenes, request, name, win):
    path = BASE/'training'/name/('step-%06d.pt' % win['step'])
    require(b.sha(path) == win['checkpoint_sha256'], 'weights')
    model, state = b.inference_model(path, cfg, 'cpu')
    rid = request['request_id']
    saved, = [r for r in d.read_lines(BASE/'test'/name/'full/predictions.jsonl') if r['request_id'] == rid]
    seed = b.seed_for('sample', 'test', rid, request.get('sample_seed', 31))
    z = torch.randn(1, 64, 12, generator=torch.Generator().manual_seed(seed))
    schedule = b.alpha_schedule(cfg)
    times = torch.linspace(999, 0, 32).round().long().tolist()
    rows = []
    for i, t in enumerate(times):
        a = schedule[t]
        nxt = schedule[times[i+1]] if i < 31 else z.new_tensor(1.)
        batch = b.encode([request], scenes, state['profile']['representation'], noisy=z, times=torch.tensor([t]))
        eps = model(batch)
        clean = (z-(1-a).sqrt()*eps)/a.sqrt()
        rows.append(dict(call=i+1, timestep=t, cumulative_alpha=a.item(),
                         epsilon_error_gain=float(((1-a)/a).sqrt()), estimated_clean=rgb_stats(clean)))
        z = nxt.sqrt()*clean+(1-nxt).sqrt()*eps
    raw = (b.unpatchify(z[0])+1)*127.5
    require(sha256(struct.pack('<768f', *raw.flatten().tolist())).hexdigest() == saved['raw_sha256'],
            'trajectory does not meet recorded sample')
    require(raw.round().clamp(0,255).byte().tolist() == saved['image'], rid)
    return dict(job=name, checkpoint_sha256=win['checkpoint_sha256'], request_id=rid, seed=seed,
                raw_sha256=saved['raw_sha256'], steps=rows)


def main():
    cfg, scenes, requests, jobs = pre.inputs()
    lock = read(BASE/'selection.json')
    audit = read(BASE/'test-audit.json')
    check.compare_lock(read(BASE/'validation-audit.json')['jobs'], lock)
    streams = defaultdict(set)
    for r in requests:
        if r['split'] != 'train' and r['task'] != 'Q':
            streams[r['split']].add(b.seed_for('sample',r['split'],r['request_id'],r.get('sample_seed',31)))
    require(len(streams['validation']) == len(streams['test']) == 288 and
            streams['validation'].isdisjoint(streams['test']), 'noise seeds')
    bank = []
    note = {}
    ranges = defaultdict(list)
    for name in jobs:
        s = audit['jobs'][name]
        win = lock['jobs'][name]['chosen']
        require(s['step'] == win['step'], 'selection')
        base = BASE/'test'/name
        mixed = base/'mixed'
        receipt = read(mixed/'receipt.json')
        require(receipt['selection_sha256'] == b.sha(BASE/'selection.json'), 'mixed lock')
        for file,digest in receipt['files'].items():
            require(b.sha(mixed/file) == digest, file)
        segments = read(mixed/'mixed.json')['segments']
        for n in (0,1):
            f = mixed/f'image-{n}-raw.pt'
            require(b.sha(f) == f.with_suffix('.pt.sha256').read_text().strip(), 'mixed SHA')
            x = torch.load(f, weights_only=True, map_location='cpu')['raw_RGB']
            require(torch.isfinite(x).all().item() and tuple(x.shape) == (16,16,3), 'mixed format')
            require(x.round().clamp(0,255).byte().tolist() == segments[n*5]['image'], 'mixed RGB')
        row = dict(step=s['step'], mixed_parseable_answers=s['mixed']['truth_available'])
        for mode in check.MODES:
            m = read(base/mode/'metrics.json')
            require(all(x['status'] == 'ok' and x['format_valid'] for x in m['rows']), 'failed output')
            t = m['tasks']
            require(all(v['valid'] == 0 and v['bright_frequency_given_valid'] is None
                        for v in m['generation_conditions'].values()), 'G denominator')
            row[mode] = dict(successes={k:v['successes'] for k,v in t.items()},
                             reconstruction_mse=t['R']['mse_mean_given_format'])
            if mode == 'no_image':
                groups = defaultdict(set)
                for q in m['rows']:
                    if q['task'] == 'Q':
                        groups[q['attribute']].add(q['answer'])
                require(len(groups) == 4 and all(len(v)==1 for v in groups.values()) and
                        [t['Q/'+k]['successes'] for k in ['color','brightness','position','pattern']] == [32,48,24,48],
                        'no-image reference')
                row[mode]['one_answer_per_attribute'] = {k:next(iter(v)) for k,v in groups.items()}
            for result in m['rows']:
                if result['task'] != 'Q':
                    require(result['parsed'].get('reason') == 'foreground_count', 'other failure')
                    ranges[mode+'/'+result['task']].append(result['parsed']['count'])
        note[name] = row
        if name in ['shared-full-seed11', 'shared-brightness_blind-seed11']:
            for rid in ('f10-red-dim-top_left-solid/r', 'f10-red-dim-top_left-solid/e', 'test/g/red/top_left/solid/11'):
                request, = [r for r in requests if r['request_id']==rid]
                bank.append(trace(cfg, scenes, request, name, win))
    report = dict(selection_sha256=b.sha(BASE/'selection.json'), source_sha256=b.sha(__file__),
                  validation_test_noise_seeds_disjoint=True, unique_noise_seeds_per_split=288,
                  mixed_raw_rgb_checked=24, tasks=note, traces=bank,
                  foreground={k:dict(total=len(v),minimum=min(v),maximum=max(v)) for k,v in ranges.items()})
    d.dump(BASE/'diagnostics.json', report)
    print(report['foreground'])
    for item in bank:
        print(item['job'], item['request_id'],[(x['timestep'],x['estimated_clean']['below_zero']+
              x['estimated_clean']['above_255']) for x in item['steps'][::31]])


if __name__ == '__main__':
    main()
