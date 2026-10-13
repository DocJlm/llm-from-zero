"""Run all declared Lab99 routes, preserve actual results, then read references."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np
import pipeline

LAB = Path(__file__).resolve().parent
ROOT = LAB.parent.parent
PARAMETERS = ('objective', 'scale', 'bias', 'block_shape')
ATOL, RTOL = 1e-10, 1e-9


def now():
    return datetime.now(timezone.utc).isoformat()


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write('\n')


def compare(actual, expected):
    """Check all fields, exact discrete identities and bounded finite numbers."""
    failures, count, numeric, worst = [], 0, 0, 0.0
    mismatch_count = 0
    def mismatch(path, reason, got=None, want=None):
        nonlocal mismatch_count
        mismatch_count += 1
        if len(failures) < 30:
            failures.append(dict(path=path, reason=reason, actual=got, expected=want))
    def walk(a, e, path):
        nonlocal count, numeric, worst
        count += 1
        if type(e) is dict:
            if type(a) is not dict:
                mismatch(path, 'not an object'); return
            if set(a) != set(e):
                mismatch(path, 'object keys differ', sorted(a), sorted(e))
            for key in e.keys() & a.keys():
                walk(a[key], e[key], f'{path}/{key}')
        elif type(e) is list:
            if type(a) is not list or len(a) != len(e):
                mismatch(path, 'array length or type differs'); return
            for i, (av, ev) in enumerate(zip(a, e)):
                walk(av, ev, f'{path}/{i}')
        elif type(e) is float:
            numeric += 1
            if type(a) not in (int, float) or not math.isfinite(a):
                mismatch(path, 'non-finite or nonnumeric', str(a), e); return
            error = abs(a - e)
            worst = max(worst, error)
            if error > ATOL + RTOL * abs(e):
                mismatch(path, 'numeric tolerance exceeded', a, e)
        elif type(a) is not type(e) or a != e:
            mismatch(path, 'discrete value differs', a, e)
    walk(actual, expected, '')
    return dict(passed=not mismatch_count, fields_checked=count, numeric_fields_checked=numeric,
                max_absolute_error=worst, mismatches=mismatch_count, first_mismatches=failures)


def check_route(trace, expected_success, expected_rejection):
    cid = trace['case_id']
    if cid in expected_rejection:
        declared = expected_rejection[cid]
        actual = {k: trace.get(k) for k in ['status', 'stage', 'error']}
        result = compare(actual, declared)
        expected_history = ['decode', 'validate', 'normalize', 'score', 'objective', 'block', 'complete']
        expected_history = expected_history[:expected_history.index(declared['stage'])+1]
        history = compare(trace.get('history'), expected_history)
        return dict(passed=result['passed'] and history['passed'], rejection=result, history=history)
    if trace['status'] != 'complete':
        return dict(passed=False, unexpected_status=trace['status'], stage=trace['stage'], error=trace.get('error'))
    expected = expected_success[cid]
    full_expected = {k: v for k, v in expected.items() if k not in {'blocks', 'coverage'}}
    full = compare(trace['full'], full_expected)
    blocked = compare(trace['blocked'], expected)
    equivalence = compare({k: v for k, v in trace['blocked'].items() if k not in {'blocks', 'coverage'}}, trace['full'])
    history = compare(trace['history'], ['decode', 'validate', 'normalize', 'score', 'objective', 'block', 'complete'])
    return dict(passed=full['passed'] and blocked['passed'] and equivalence['passed'] and history['passed'],
                full=full, blocked=blocked, paths_agree=equivalence, history=history)


def supplementary(traces, cases):
    checks = []
    def record(name, passed, details=None):
        checks.append(dict(name=name, passed=bool(passed), details=details))
    by_id = {t['case_id']: t for t in traces if t['status'] == 'complete'}
    declarations = {c['case_id']: c for c in cases}
    for cid, t in by_id.items():
        output = t['blocked']; m, n = output['shape']
        blocks = output['blocks']
        record(cid+' all pairs covered once', all(x == 1 for row in output['coverage'] for x in row) and sum(b['pairs'] for b in blocks) == m*n)
        for key, axis in [('row_probability', 1), ('column_probability', 0)]:
            values = np.asarray(output[key])
            record(cid+' '+key+' normalized and ignored zero',
                   np.allclose(values.sum(axis=axis), 1, rtol=0, atol=1e-12) and np.all(values[np.asarray(output['ignored'])] == 0))
    mutations = [
        ('C02', 'wrong softmax axis', lambda x: x.update(row_probability=deepcopy(x['column_probability']))),
        ('C02', 'wrong gradient with unchanged loss', lambda x: x['gradient']['image_raw'][0].__setitem__(0, x['gradient']['image_raw'][0][0]+0.1)),
        ('S01', 'wrong mean over all pairs', lambda x: x.update(loss=x['loss']/2)),
        ('S03', 'ignored pair has gradient', lambda x: x['gradient']['logits'][0].__setitem__(1, 0.1)),
        ('C03', 'local diagonal labels after permutation', lambda x: x['positive'][0].__setitem__(0, True)),
        ('M01', 'multi positive mass target replaced by mean', lambda x: x['objective_detail']['row_target'][0].__setitem__(0, 0.5)),
    ]
    for cid, name, mutate in mutations:
        if cid in by_id:
            original = by_id[cid]['full']; changed = deepcopy(original); mutate(changed)
            result = compare(changed, original)
            record('comparator rejects '+name, not result['passed'], result['first_mismatches'])
    for left, right in [('C02', 'C03'), ('C02', 'C04'), ('C02', 'C05'), ('C01', 'M08'), ('C01', 'M09')]:
        if left in by_id and right in by_id:
            result = compare(by_id[left]['full']['loss'], by_id[right]['full']['loss'])
            record(f'{left}/{right} expected loss invariance', result['passed'], result)
    if 'M01' in by_id and 'M02' in by_id:
        record('mass and mean really differ', by_id['M01']['full']['loss'] < by_id['M02']['full']['loss'])
    if 'R01' in by_id and 'R02' in by_id:
        a, b = by_id['R01']['full'], by_id['R02']['full']
        record('duplicate candidate changes softmax denominator', abs(a['row_probability'][0][0]-0.75)<1e-12 and abs(b['row_probability'][0][0]-3/7)<1e-12)
        record('same pair sigmoid independent of candidates', a['sigmoid_probability'][0][0] == b['sigmoid_probability'][0][0])
    if 'C02' in by_id:
        c = declarations['C02']; raw = (LAB/c['input']).read_bytes()
        params = {k: c[k] for k in PARAMETERS}
        towers, ids, positive, ignored, valid = pipeline.validate(pipeline.strict_json(raw), params)
        ni, u = pipeline.normalize(towers[0]); nt, v = pipeline.normalize(towers[1])
        original_score = pipeline.score_full
        def injected_failure(*args, **kwargs):
            raise RuntimeError('injected score-path fault')
        pipeline.score_full = injected_failure
        try:
            blocks, execution = pipeline.calculate_blocks(u, v, ni, nt, ids, positive, ignored, valid, params)
            result = compare(pipeline.serializable(blocks), by_id['C02']['blocked'])
            record('blocks run while full-score function is disabled', result['passed'], execution)
            actual_failure = pipeline.process(raw, params)
            record('unexpected error is not a declared rejection',
                   actual_failure['status']=='error' and actual_failure['stage']=='score' and actual_failure['error']=='RuntimeError',actual_failure)
        finally:
            pipeline.score_full = original_score
        malformed = pipeline.process(b'{', params)
        record('malformed JSON reports decode failure', malformed['status']=='rejected' and malformed['stage']=='decode' and malformed['error']=='invalid_json', malformed)
    return dict(status='passed' if all(c['passed'] for c in checks) else 'failed', checks=checks,
                checks_count=len(checks), passed=sum(c['passed'] for c in checks),
                scope='actual NumPy traces and diagnostic injections; subset skips checks requiring absent cases; no model training')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--case', action='append', default=[])
    args = parser.parse_args()
    relative = Path(args.output)
    if relative.is_absolute():
        parser.error('output must be relative to this lab')
    destination = (LAB/relative).resolve()
    results_root = (LAB/'results').resolve()
    if destination == results_root or not destination.is_relative_to(results_root):
        parser.error('output must be a new child of this lab/results')
    if destination.exists():
        parser.error('output already exists; preserving all evidence')
    phase_events = []
    freeze_path = LAB/'input-freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    frozen_paths = {}
    for item in freeze['files']:
        p = (ROOT/item['path']).resolve()
        if not p.is_relative_to(ROOT) or identity(p) != item:
            parser.error('frozen identity mismatch: '+item['path'])
        frozen_paths[item['path']] = p
    phase_events.append(dict(event='all_frozen_bytes_verified_without_parsing_expectations', at=now()))
    cases = json.loads((LAB/'cases.json').read_text(encoding='utf-8'))['cases']
    # Remove declaration answers; only the reference file after calculation grades them.
    cases = [{k: v for k, v in c.items() if not k.startswith('expected_')} for c in cases]
    all_ids = {c['case_id'] for c in cases}
    if set(args.case)-all_ids:
        parser.error('unknown case IDs: '+', '.join(sorted(set(args.case)-all_ids)))
    selected = [c for c in cases if not args.case or c['case_id'] in args.case]
    for c in selected:
        src = (LAB/c['input']).resolve()
        if not src.is_relative_to(LAB/'fixtures') or src.relative_to(ROOT).as_posix() not in frozen_paths:
            parser.error('source is outside frozen fixture set')
    destination.mkdir(parents=True, exist_ok=False)
    for item in freeze['files']:
        target = destination/'input-copy'/item['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(frozen_paths[item['path']].read_bytes())
    freeze_copy = destination/'input-copy'/freeze_path.relative_to(ROOT)
    with freeze_copy.open('xb') as stream:
        stream.write(freeze_path.read_bytes())
    for source in [LAB/'pipeline.py', Path(__file__)]:
        target = destination/'source-copy'/(source.name+'.txt')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(source.read_bytes())
    started = time.perf_counter(); traces = []
    for c in selected:
        params = {key: c[key] for key in PARAMETERS}
        source = LAB/c['input']
        result = pipeline.process(source.read_bytes(), params)
        trace = dict(case_id=c['case_id'], parameters=params, input_identity=identity(source), **result)
        save_json(destination/'cases'/c['case_id']/'trace.json', trace)
        traces.append(trace)
    phase_events.append(dict(event='all_selected_cases_calculated', at=now(), count=len(traces)))
    reference = json.loads((LAB/'expectations.json').read_text(encoding='utf-8'))
    phase_events.append(dict(event='reference_first_semantic_parse', at=now()))
    route_checks = {t['case_id']: check_route(t, reference['successful_cases'], reference['declared_rejections']) for t in traces}
    extra = supplementary(traces, selected)
    save_json(destination/'supplementary.json', extra)
    passed = sum(c['passed'] for c in route_checks.values())
    report = dict(status='passed' if passed==len(selected) and extra['status']=='passed' else 'failed',
                  full_matrix=len(selected)==len(cases), total_declared=len(cases), selected=len(selected),
                  passed=passed, failed=len(selected)-passed,
                  actual_status_counts={s:sum(t['status']==s for t in traces) for s in ['complete','rejected','error']},
                  route_checks=route_checks, supplementary_checks=extra['checks_count'],
                  supplementary_passed=extra['passed'], phases=phase_events, elapsed_seconds=time.perf_counter()-started,
                  environment=dict(python=sys.version, numpy=np.__version__, platform=platform.platform()),
                  input_freeze=identity(freeze_path), sources=[identity(LAB/'pipeline.py'),identity(Path(__file__))],
                  scope='authored small vector CPU NumPy arithmetic; no pretrained models, training, tokenizer, GPU or timing claim for real hardware workloads')
    save_json(destination/'report.json', report)
    manifest = dict(files=[dict(path=p.relative_to(destination).as_posix(),bytes=p.stat().st_size,
                               sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                          for p in sorted(destination.rglob('*')) if p.is_file()])
    save_json(destination/'manifest.json', manifest)
    print(json.dumps({k:report[k] for k in ['status','full_matrix','selected','passed','failed','actual_status_counts','supplementary_checks','supplementary_passed','elapsed_seconds']},ensure_ascii=False))
    if report['status']!='passed':
        for cid, result in route_checks.items():
            if not result['passed']:
                print(cid, json.dumps(result,ensure_ascii=False))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
