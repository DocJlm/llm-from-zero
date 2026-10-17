"""Execute the frozen Lab107 A cases and preserve first-run evidence."""
from pathlib import Path
from fractions import Fraction
from datetime import datetime, timezone
import argparse
import ast
import copy
import hashlib
import json
import platform
import sys
import time
import traceback

from timeline import TimelineError, execute

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]


def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def compare(expected, actual, where='result'):
    check(type(actual) is type(expected), f'{where}: type {type(actual).__name__} != {type(expected).__name__}')
    if isinstance(expected, dict):
        for key, value in expected.items():
            check(key in actual, f'{where}: missing {key}')
            compare(value, actual[key], where+'.'+key)
    elif isinstance(expected, list):
        check(len(expected) == len(actual), where+': different lengths')
        for i, (wanted, found) in enumerate(zip(expected, actual)):
            compare(wanted, found, f'{where}[{i}]')
    else:
        check(actual == expected, f'{where}: {actual!r} != {expected!r}')


def payload(material, case):
    source = copy.deepcopy(material['source'])
    for edit in case.get('source_edits', []):
        container = source
        for part in edit['path'][:-1]:
            container = container[part]
        container[edit['path'][-1]] = copy.deepcopy(edit['value'])
    meta = {'id', 'operation', 'source_edits', 'expected_status', 'expected_reason'}
    arguments = {k: copy.deepcopy(v) for k,v in case.items() if k not in meta}
    packets = copy.deepcopy(material['packet_table']) if case['operation'] == 'packet_order' else None
    return source, arguments, packets


def check_sampling_trace(source, result):
    """Check all saved source mappings, not just the expected summary subset."""
    tb = Fraction(*source['time_base'])
    origin = int(source['origin_tick'])
    frame_by_id = {f['frame_id']: f for f in source['frames']}
    records = result['records']
    check(result['query_count'] == len(records), 'trace query denominator')
    check(result['frames'] == [r['frame_id'] for r in records], 'trace frame summary')
    check(result['statuses'] == [r['status'] for r in records], 'trace status summary')
    check(result['queries'] == [r['query'] for r in records], 'trace query summary')
    count = sum(r['status'] == 'selected' for r in records)
    check(result['successes'] == count, 'trace success numerator')
    wanted_ratio = str(Fraction(count,len(records))) if records else None
    check(result['success_fraction'] == wanted_ratio, 'trace ratio including failures')
    chosen = set()
    for row in records:
        candidate = row['candidate']
        q = Fraction(row['query'])
        if candidate is not None:
            f = frame_by_id[candidate['frame_id']]
            t = (int(f['pts_tick'])-origin)*tb
            check(candidate['pts_tick'] == f['pts_tick'], 'candidate source integer retained')
            check(Fraction(candidate['time']) == t, 'candidate source time')
            check(Fraction(candidate['signed_error']) == t-q, 'candidate signed error')
            check(Fraction(candidate['abs_error']) == abs(t-q), 'candidate absolute error')
            check(candidate['future'] is (t>q), 'candidate future flag')
        if row['status'] == 'selected':
            check(candidate is not None and row['frame_id'] == candidate['frame_id'], 'selection uses recorded candidate')
            for field in ('signed_error','abs_error','future'):
                check(row[field] == candidate[field], 'selected trace '+field)
            chosen.add(row['frame_id'])
            f = frame_by_id[row['frame_id']]
            t = (int(f['pts_tick'])-origin)*tb
            if result['policy'] == 'causal_previous':
                check(t <= q, 'causal query cannot see future')
            if result['policy'] == 'hold_interval':
                check(f['duration_tick'] is not None and t <= q < t+int(f['duration_tick'])*tb,
                      'hold belongs to known half-open span')
        else:
            check(all(row[k] is None for k in ('frame_id','signed_error','abs_error','future')),
                  'rejection cannot masquerade as selected')
    check(result['unique_frames'] == len(chosen), 'distinct source identity count')
    check(result['unique_contents'] == len({frame_by_id[f]['content_id'] for f in chosen}), 'distinct content identity count')
    visible = any(frame_by_id[f]['state']['lamp_on'] for f in chosen)
    check(result['lamp_evidence'] == ('observed' if visible else 'unobserved'), 'visibility not event absence')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error('optimized Python is excluded from this evidence runner')
    out = Path(args.output).resolve()
    allowed = (LAB/'results').resolve()
    if out == allowed or allowed not in out.parents:
        parser.error('output must be a new directory under this lab/results')
    if out.exists():
        parser.error('output already exists; refusing to overwrite evidence')
    receipt = ROOT/'research/video-timeline-freeze-acceptance-v1.json'
    frozen = json.loads(receipt.read_text(encoding='utf-8'))
    for item in frozen['frozen_files']:
        check(identity(ROOT/item['path']) == item, 'frozen identity '+item['path'])
    inputs = LAB/'timeline-inputs-v1.json'
    expectations = LAB/'timeline-expected-v1.json'
    material = json.loads(inputs.read_text(encoding='utf-8'))
    expected = json.loads(expectations.read_text(encoding='utf-8'))
    answers = {row['id']: row['expected'] for row in expected['cases']}
    check(len(answers) == len(material['cases']) == 23, 'frozen positive case count')
    check(len(material['rejection_cases']) == 22, 'frozen rejection count')
    tree = ast.parse((LAB/'timeline.py').read_text(encoding='utf-8'))
    imports = {node.module for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)}
    imports |= {alias.name for node in ast.walk(tree) if isinstance(node,ast.Import) for alias in node.names}
    check(imports <= {'bisect','dataclasses','fractions','re'}, 'processor dependency boundary')
    out.mkdir(parents=True, exist_ok=False)
    for original, saved in [(inputs,'authored-inputs.json'),(expectations,'declared-expectations.json'),
                            (LAB/'TIMELINE_SPEC_V1.md','execution-spec.md'),(LAB/'timeline.py','processor-source.py'),
                            (Path(__file__).resolve(),'probe-source.py')]:
        (out/saved).write_bytes(original.read_bytes())
    report = {'scope':'Actual standard-library authored timing/selection/clock calculations; no media or model',
              'started_at':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
              'freeze_receipt':identity(receipt),'sources':[identity(LAB/n) for n in ('timeline.py','timeline_probe.py')],
              'frozen_files':frozen['frozen_files'],'cases':[],'rejections':[],
              'processor_imports':sorted(imports),'comparator':'Strict types, exact expected fields, complete saved sampling-trace invariants'}
    results = []
    started = time.perf_counter()
    for case in material['cases']:
        row = {'id':case['id'],'operation':case['operation'],'passed':False}
        source, arguments, packets = payload(material, case)
        before = copy.deepcopy((source,arguments,packets))
        actual = None
        try:
            actual = execute(source, case['operation'], arguments, packets=packets)
            results.append({'id':case['id'],'operation':case['operation'],'source':source,'arguments':arguments,'result':actual})
            check((source,arguments,packets) == before, 'input mutation')
            compare(answers[case['id']], actual)
            if case['operation'] in ('sample','uniform_slots'):
                check_sampling_trace(source, actual)
            json.dumps(actual, allow_nan=False)
            row['passed'] = True
        except Exception:
            row['failure'] = traceback.format_exc()
            if actual is None:
                results.append({'id':case['id'],'operation':case['operation'],'source':source,'arguments':arguments,'result':None,'failure':row['failure']})
        report['cases'].append(row)
    for case in material['rejection_cases']:
        row = {'id':case['id'],'expected_reason':case['expected_reason'],'passed':False}
        source, arguments, packets = payload(material, case)
        before = copy.deepcopy((source,arguments,packets))
        try:
            row['unexpected_result'] = execute(source, case['operation'], arguments, packets=packets)
        except TimelineError as exc:
            row.update(actual_reason=exc.code, exception=type(exc).__name__, message=str(exc))
            row['passed'] = exc.code == case['expected_reason'] and (source,arguments,packets) == before
        except Exception:
            row['failure'] = traceback.format_exc()
        report['rejections'].append(row)
    report['elapsed_seconds'] = time.perf_counter()-started
    report['passed'] = all(row['passed'] for row in report['cases']+report['rejections'])
    report['passed_cases'] = sum(r['passed'] for r in report['cases'])
    report['passed_rejections'] = sum(r['passed'] for r in report['rejections'])
    (out/'results.json').write_bytes((json.dumps(results,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
    report['artifacts'] = [identity(p) for p in sorted(out.iterdir()) if p.is_file()]
    (out/'report.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
    print(json.dumps({'passed':report['passed'],'cases':f"{report['passed_cases']}/23",
                      'rejections':f"{report['passed_rejections']}/22",'output':str(out)},ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
