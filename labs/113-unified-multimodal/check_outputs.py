"""Recompute scores from Lab113 output bytes using only the Python standard library."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from struct import Struct

import data_eval_v1 as d

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[1]/'research/first-edition-review/part16-lab113'
RGB = Struct('<768f')
MODES = ['full', 'no_image', 'no_text']


def require(ok, name):
    if not ok:
        raise ValueError(str(name))


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def inspect(folder, scenes, requests, split, mode, profile, step, checkpoint_sha):
    m = read(folder/'sample.json')
    require((m['split'], m['condition_mode'], m['profile'], m['next_step'], m['checkpoint_sha256']) ==
            (split, mode, profile, step, checkpoint_sha), folder)
    require(m['sample_steps'] == 32 and m['sample_seed'] == 31 and m['inference_device'] == 'cpu'
            and m['complete_request_plan'] and m['requests_selected'] == 672, 'sampling settings')
    for name, key in [('raw.f32le', 'raw'), ('predictions.jsonl', 'predictions'), ('metrics.json', 'metrics')]:
        require(digest(folder/name) == m[key+'_sha256'], folder/name)
    preds = d.read_lines(folder/'predictions.jsonl')
    expected = [r for r in requests if r['split'] == split]
    require(len(preds) == len(expected) == 672, 'coverage')
    enriched = {}
    raw = (folder/'raw.f32le').read_bytes()
    offset = 0
    counts = Counter()
    for r, p in zip(expected, preds, strict=True):
        name, t = r['request_id'], r['task']
        require(name == p['request_id'], name)
        if p['status'] != 'ok':
            counts['errors'] += 1
            continue
        if t == 'Q':
            counts['answers'] += 1
            enriched[name] = p['answer']
            continue
        require(p['raw_file'] == 'raw.f32le' and p['raw_offset_bytes'] == offset and p['model_calls'] == 32, name)
        data = raw[offset:offset+RGB.size]
        require(sha256(data).hexdigest() == p['raw_sha256'], name)
        floats = RGB.unpack(data)
        require(all(map(isfinite, floats)), name)
        n = sum(x < 0 or x > 255 for x in floats)
        require(abs(n/768-p['float_out_of_range_fraction']) < 3.1e-8, 'range')
        integers = [min(255, max(0, round(x))) for x in floats]
        require(integers == d.flatten(p['image']), 'round or clip')
        counts[t+'_out_of_range'] += n
        counts['images'] += 1
        enriched[name] = p['raw_sha256']
        offset += RGB.size
    require(offset == len(raw), 'unreferenced tail')
    report = d.evaluate(scenes, requests, preds, split)
    require(report == read(folder/'metrics.json'), 'metrics or per-row results')
    tasks = report['tasks']
    require(tasks['R']['format_valid'] == tasks['R']['mse_count'] == 96, 'ineligible point')
    for rec, pred in zip(report['rows'], preds, strict=True):
        if rec['task'] != 'Q' and rec['format_valid']:
            area = sum(max(pixel)-min(pixel) >= 40 for row in pred['image'] for pixel in row)
            if area != 16:
                require(rec['parsed'] == dict(valid=False, reason='foreground_count', count=area), 'area')
            counts[rec['task']+'_area_is_16'] += int(area == 16)
            counts[rec['task']+'_parseable'] += int(rec['parsed']['valid'])
    return dict(counts=dict(counts), tasks=tasks, sample_sha256=digest(folder/'sample.json')), enriched


def key(stats, step):
    tasks = stats['tasks']
    scores = [tasks[t]['successes']/tasks[t]['requests'] for t in 'QGE']
    return [min(scores), sum(scores)/3, -tasks['R']['mse_mean_given_format'], -step]


def validate(root, scenes, requests):
    rows = {}
    plan = read(HERE/'results/b-plan-v1/plan.json')
    for job in d.read_lines(HERE/'results/b-plan-v1/jobs.jsonl'):
        name = job['job_id']
        checks = []
        profile = dict(device='cpu', **{k: job[k] for k in ('sharing','representation','seed','micro_batch')})
        for step in range(200, 2001, 200):
            place = root/'validation'/name/str(step)
            model = digest(root/'training'/name/f'step-{step:06}.pt')
            require(read(place/'sample.json')['protocol'] == plan['protocol'], name)
            stats, _ = inspect(place, scenes, requests, 'validation', 'full', profile, step, model)
            checks.append(dict(step=step, key=key(stats, step), counts=stats['counts'],
                               sample_sha256=stats['sample_sha256'], checkpoint_sha256=model))
        rows[name] = dict(candidates=checks, chosen=max(checks, key=lambda r: r['key']))
    return rows


def compare_lock(rows, lock):
    require(rows.keys() == lock['jobs'].keys(), 'job coverage')
    for name, row in rows.items():
        selected = lock['jobs'][name]
        require(selected['chosen']['step'] == row['chosen']['step'], 'selection')
        for a, c in zip(row['candidates'], selected['candidates'], strict=True):
            require(all(a[k] == c[k] for k in ['step','key','checkpoint_sha256','sample_sha256']), name)


def test(root, scenes, requests):
    lock = read(root/'selection.json')
    fingerprint = digest(root/'selection.json')
    plan = read(HERE/'results/b-plan-v1/plan.json')
    require(lock['protocol'] == plan['protocol'] and lock['jobs_sha256'] == plan['jobs_sha256'], 'protocol')
    require(set(lock['jobs']) == {j['job_id'] for j in d.read_lines(HERE/'results/b-plan-v1/jobs.jsonl')}, 'jobs')
    tasks = {r['request_id']:r['task'] for r in requests if r['split'] == 'test'}
    out = {}
    for name, choice in lock['jobs'].items():
        win = choice['chosen']
        require([c['step'] for c in choice['candidates']] == list(range(200, 2001, 200)) and
                max(choice['candidates'], key=lambda c: c['key']) == win, 'winner')
        base = root/'test'/name
        summary = dict(step=win['step'])
        records = {}
        for mode in MODES:
            place = base/mode
            m = read(place/'sample.json')
            require(m['selection_sha256'] == fingerprint and m['utc_start'] >= lock['utc_frozen'] and
                    m['protocol'] == lock['protocol'] and m['runner_sha256'] == lock['runner_sha256'], name)
            summary[mode], records[mode] = inspect(place, scenes, requests, 'test', mode, choice['profile'],
                                                  win['step'], win['checkpoint_sha256'])
        for mode, unchanged in [('no_image','G'), ('no_text','RE')]:
            diff = Counter()
            for rid, t in tasks.items():
                if records['full'].get(rid) != records[mode].get(rid):
                    diff[t] += 1
                if t in unchanged:
                    require(rid in records['full'] and rid in records[mode] and diff[t] == 0, (mode, rid))
            summary[mode]['changed_answers_or_float_images'] = {t:diff[t] for t in 'QRGE'}
        blind = choice['profile']['representation'] == 'brightness_blind'
        for mode in MODES:
            same = Counter()
            for rid, task in tasks.items():
                if task == 'Q' and '-dim-' in rid:
                    bright = rid.replace('-dim-', '-bright-')
                    require(rid in records[mode] and bright in records[mode], 'missing Q')
                    same[rid.split('/q-')[1]] += int(records[mode][rid] == records[mode][bright])
            if blind or mode == 'no_image':
                require(sum(same.values()) == 192, 'paired answers')
            summary[mode]['same_answers_within_48_pairs'] = dict(same)
        mixed = read(base/'mixed/mixed.json')
        require(mixed['checkpoint_sha256'] == win['checkpoint_sha256'] and len(mixed['segments']) == 10, 'mixed')
        correct = total = valid = 0
        for i in (0, 5):
            image, *texts = mixed['segments'][i:i+5]
            parsed = d.parse_square(image['image'])
            require(image['parsed'] == parsed and image['pixel_sha256'] == d.pixel_hash(image['image'])
                    and image['slot'] == 'image-'+str(i//5), 'G slot')
            matched = parsed['valid'] and all(parsed[k] == v for k,v in image['condition'].items())
            require(matched == image['condition_success'], 'mixed condition')
            valid += matched
            require([t['attribute'] for t in texts] == ['color','brightness','position','pattern'], 'questions')
            for t in texts:
                require(t['ref'] == image['slot'] and t['input_pixel_sha256'] == image['pixel_sha256'], 'reference')
                truth = parsed[t['attribute']] if parsed['valid'] else None
                ok = truth is not None and t['answer'] == truth
                require(t['truth'] == truth and t['correct'] == ok, 'truth')
                total += truth is not None
                correct += ok
        require(mixed['truth_available'] == total and mixed['correct'] == correct and
                mixed['condition_successes'] == valid and mixed['correct_per_all_text_requests'] == correct/8 and
                mixed['accuracy_given_parseable_image'] == (correct/total if total else None), 'mixed counts')
        summary['mixed'] = dict(truth_available=total, correct=correct, condition_successes=valid)
        out[name] = summary
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=DEFAULT)
    p.add_argument('--validation', action='store_true', help='full repository only')
    p.add_argument('--write', type=Path)
    a = p.parse_args()
    scenes, requests = d.load_data(HERE/'results/data-v1')
    if a.validation:
        rows = validate(a.root, scenes, requests)
        if (a.root/'selection.json').exists():
            compare_lock(rows, read(a.root/'selection.json'))
    else:
        rows = test(a.root, scenes, requests)
    for name, row in rows.items():
        if a.validation:
            print(name, row['chosen']['step'])
        else:
            t = row['full']['tasks']
            print(name, row['step'], 'Q', t['Q']['successes'], '/384  brightness', t['Q/brightness']['successes'],
                  '/96  R G E', *(t[k]['successes'] for k in 'RGE'))
    if a.write:
        result = dict(checker_sha256=digest(Path(__file__)), validation=a.validation, jobs=rows)
        a.write.write_bytes((json.dumps(result, indent=2, allow_nan=False)+'\n').encode())


if __name__ == '__main__':
    main()
