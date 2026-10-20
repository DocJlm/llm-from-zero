"""Bounded arithmetic and provenance checks, NOT a natural-language truth judge.

Python standard library only. Author assessments live in a separate file and
are deliberately not read by this program.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def strict_json(text):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('duplicate JSON key: ' + k)
            result[k] = v
        return result
    def invalid(value):
        raise ValueError('nonfinite JSON number: ' + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)


def pointer(obj, path):
    if path == '':
        return obj
    if not path.startswith('/'):
        raise ValueError('pointer must start with /')
    for part in path[1:].split('/'):
        part = part.replace('~1', '/').replace('~0', '~')
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def sources(base):
    lock_bytes = (base / 'source-lock-v1.json').read_bytes()
    lock = strict_json(lock_bytes.decode('utf-8'))
    if lock['schema'] != 'lab124-source-lock-v1':
        raise ValueError('unsupported source lock')
    loaded = {}
    for row in lock['files']:
        path = (base / row['path']).resolve()
        if not path.is_relative_to(base.resolve()):
            raise ValueError('source escapes bundle')
        raw = path.read_bytes()
        if len(raw) != row['bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
            raise ValueError('source bytes changed: ' + row['id'])
        if row['id'] in loaded:
            raise ValueError('duplicate source id')
        if path.suffix == '.json':
            loaded[row['id']] = strict_json(raw.decode('utf-8'))
        elif path.suffix == '.jsonl':
            loaded[row['id']] = [strict_json(line) for line in raw.decode('utf-8').splitlines()]
        else:
            loaded[row['id']] = raw.decode('utf-8')
    return lock, loaded, hashlib.sha256(lock_bytes).hexdigest()


def derive(loaded):
    facts = {}
    def fact(key, value, unit, refs, operation='identity'):
        facts[key] = {'value': value, 'unit': unit, 'operation': operation,
                      'references': [{'source': src, 'pointer': p, 'value': pointer(loaded[src], p)} for src, p in refs]}
    def direct(key, src, path, unit):
        fact(key, pointer(loaded[src], path), unit, [(src, path)])
    direct('removed_exact', 'small_material', '/training_exact_copies_removed', 'documents')
    direct('arms_identical', 'small_material', '/arms_identical_token_streams', 'boolean')
    direct('effect_enabled', 'small_material', '/effect_comparison_enabled', 'boolean')
    direct('base_nll', 'capability', '/results/base/cpu-new-validation/teacher_forced/content_mean_nll', 'nats/content-target')
    direct('full_nll', 'capability', '/results/full-17081/cpu-new-validation/teacher_forced/content_mean_nll', 'nats/content-target')
    direct('full_correct', 'capability', '/results/full-17081/cpu-new-validation/generation/counts/correct', 'questions')
    direct('full_attempts', 'capability', '/results/full-17081/cpu-new-validation/generation/attempts', 'questions')
    direct('full_unsupported_rate', 'capability', '/results/full-17081/cpu-new-validation/generation/unsupported_answer_rate', 'fraction')
    direct('base_copy_correct', 'capability', '/results/base/cpu-old-train/generation/by_category/copy/counts/correct', 'questions')
    direct('lora_copy_correct', 'capability', '/results/lora-17081/cpu-old-train/generation/by_category/copy/counts/correct', 'questions')
    r = '/old_task_retention/lora-17081/cpu-old-train/copy/'
    for key in ['kept', 'lost', 'gained', 'neither', 'n']:
        direct('copy_' + key, 'capability', r + key, 'questions')
    direct('conditional_retention', 'capability', '/old_task_retention/lora-17081/cpu-old-validation/copy/retained_among_base_correct', 'fraction-or-null')
    direct('conditional_base_correct', 'capability', '/old_task_retention/lora-17081/cpu-old-validation/copy/base_correct', 'questions')
    metrics = loaded['evidence']['metrics']
    for split in ['all', 'confirmation']:
        selected = []
        for policy in ['atomic', 'adjacent']:
            matches = [i for i, row in enumerate(metrics) if row['split'] == split and row['policy'] == policy]
            if len(matches) != 1:
                raise ValueError('ambiguous evidence metric')
            i = matches[0]
            selected.append(i)
            for field in ['answerable', 'all_required_count', 'covered_paragraphs', 'required_paragraphs']:
                direct(f'{split}_{policy}_{field}', 'evidence', f'/metrics/{i}/{field}', 'count')
        a, b = (metrics[i] for i in selected)
        if a['answerable'] <= 0 or a['answerable'] != b['answerable']:
            raise ValueError('incomparable evidence denominators')
        refs = [('evidence', f'/metrics/{i}/{f}') for i in selected for f in ['all_required_count', 'answerable']]
        fact(split + '_evidence_pp', 100 * (b['all_required_count']/b['answerable'] - a['all_required_count']/a['answerable']),
             'percentage-points', refs, '100*(adjacent_count/adjacent_n - atomic_count/atomic_n)')
    direct('model_results', 'evidence', '/model_results', 'unknown-or-results')
    direct('fp32_bytes', 'resources', '/cases/0/parameter_storage_bytes', 'bytes')
    if loaded['resources']['cases'][0]['dtype'] != 'float32':
        raise ValueError('unexpected dtype')
    fact('fp32_gib', facts['fp32_bytes']['value'] / 2**30, 'GiB-parameter-elements-only',
         [('resources', '/cases/0/parameter_storage_bytes')], 'bytes / 2**30')
    direct('actual_model_forward', 'resources', '/actual_model_forward_calls', 'calls')
    return facts


def equal(actual, expected):
    # True must not silently equal 1; null is not zero. No arbitrary expression evaluation.
    if isinstance(actual, bool) or isinstance(expected, bool) or actual is None or expected is None:
        return type(actual) is type(expected) and actual == expected
    if isinstance(actual, (float, int)) and isinstance(expected, (float, int)):
        if not (math.isfinite(actual) and math.isfinite(expected)):
            raise ValueError('nonfinite comparison')
        return math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9)
    return type(actual) is type(expected) and actual == expected


def check(base, cases_path):
    lock, loaded, lock_sha = sources(base)
    facts = derive(loaded)
    raw_cases = cases_path.read_bytes()
    cases = strict_json(raw_cases.decode('utf-8'))
    if cases['schema'] != 'lab124-authored-claims-v1':
        raise ValueError('unsupported cases')
    rows, seen = [], set()
    for case in cases['claims']:
        if case['id'] in seen:
            raise ValueError('duplicate claim id')
        seen.add(case['id'])
        checks = []
        for probe in case['probes']:
            value = facts[probe['fact']]['value']
            checks.append({'fact': probe['fact'], 'expected': probe['expected'], 'actual': value,
                           'matched': equal(value, probe['expected'])})
        rows.append({'id': case['id'], 'text': case['text'], 'checks': checks,
                     'numeric_status': 'matched' if checks and all(p['matched'] for p in checks) else 'mismatch' if checks else 'not_checked',
                     'semantic_status': 'not_evaluated'})
    return {'schema': 'lab124-mechanical-report-v1', 'source_files_verified': len(lock['files']),
            'source_lock_sha256': lock_sha, 'cases_sha256': hashlib.sha256(raw_cases).hexdigest(),
            'facts': facts, 'claims': rows, 'model_calls': 0,
            'scope': 'fixed-source equality, typed null/boolean handling and declared arithmetic only; not truth, licensing or independent review'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases', type=Path, default=BASE / 'claims-v1.json')
    parser.add_argument('--out', type=Path, required=True, help='a NEW result directory')
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('output exists; choose a new result directory')
    report = check(BASE, args.cases)
    # Mismatched authored critique examples are expected results, not execution failure.
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    (args.out / 'reporting_v1.py').write_bytes(Path(__file__).read_bytes())
    (args.out / 'claims-input.json').write_bytes(args.cases.read_bytes())
    print(json.dumps({'claims': len(report['claims']), 'numeric_matched': sum(r['numeric_status']=='matched' for r in report['claims']),
                      'semantic_status': 'not_evaluated', 'model_calls': 0}))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, IndexError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
