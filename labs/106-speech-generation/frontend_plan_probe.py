"""Execute frozen author fixtures once, preserving plans and failure evidence."""

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import traceback

from frontend_plan import plan_phonemes


LAB = Path(__file__).resolve().parent


def identity(path):
    data = path.read_bytes()
    return {'name': path.name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def verify_plan(payload, expected, actual):
    require(actual['status'] == expected['status'], 'status')
    require(actual['error'] == expected['error'], 'error')
    require([c['span'] for c in actual['chunks']] == expected['spans'], 'frozen spans')
    require(actual['text'] == payload['text'], 'original text retained')
    require(actual['phonemes'] == payload['phonemes'], 'original phones retained')
    require(actual['text_coverage_verified'] is False, 'no invented text coverage')
    require(actual['audio_complete'] is None, 'no invented audio result')
    if actual['status'] == 'blocked':
        require(actual['chunks'] == [], 'blocked request must not expose usable prefix')
        require(actual['phoneme_partition_complete'] is False, 'blocked coverage')
        if actual['error'] == 'unknown_phonemes':
            require(actual['details'] == [{'offset': i, 'char': c}
                    for i, c in enumerate(payload['phonemes']) if c not in payload['vocab']],
                    'every unknown occurrence retained')
        return
    require(actual['phoneme_partition_complete'] is True, 'partition flag')
    joined, cursor = '', 0
    for chunk in actual['chunks']:
        a, b = chunk['span']
        require(a == cursor and b > a, 'contiguous nonempty intervals')
        require(chunk['phonemes'] == payload['phonemes'][a:b], 'exact source interval')
        require(1 <= b - a <= payload['max_phones'] <= 510, 'context bound')
        require(chunk['text_span'] is None, 'no guessed text alignment')
        ids = chunk['token_ids']
        require(len(ids) == b - a + 2 and ids[0] == ids[-1] == 0, 'two model boundaries')
        for offset, char in enumerate(payload['phonemes'][a:b]):
            require(ids[offset + 1] == payload['vocab'][char], 'one ID per source codepoint')
        require(chunk['voice_row'] == b - a - 1, 'length-indexed voice')
        require(0 <= chunk['voice_row'] < payload['voice_rows'], 'voice index within first axis')
        joined += chunk['phonemes']
        cursor = b
    require(cursor == len(payload['phonemes']) and joined == payload['phonemes'], 'full concatenation')


def malformed_cases(base):
    cases = []

    def changed(name, field, value):
        p = copy.deepcopy(base)
        p[field] = value
        cases.append((name, p))

    changed('unexpected_expected', 'expected', {'status': 'ready_for_model'})
    changed('bool_limit', 'max_phones', True)
    changed('limit_over_510', 'max_phones', 511)
    changed('zero_limit', 'max_phones', 0)
    changed('bool_voice_rows', 'voice_rows', True)
    changed('zero_voice_rows', 'voice_rows', 0)
    changed('blank_text', 'text', '  ')
    changed('nonstring_phones', 'phonemes', [])
    changed('empty_vocab', 'vocab', {})
    changed('multicodepoint_key', 'vocab', {'aa': 1})
    changed('zero_vocab_id', 'vocab', {'a': 0})
    changed('duplicate_vocab_id', 'vocab', {'a': 1, 'b': 1})
    changed('bool_vocab_id', 'vocab', {'a': True})
    changed('issues_not_list', 'frontend_issues', 'missing')
    changed('issue_blank', 'frontend_issues', [' '])
    changed('issue_not_string', 'frontend_issues', [None])
    changed('surrogate_phone', 'phonemes', '\ud800')
    missing = copy.deepcopy(base)
    del missing['text']
    cases.extend([('missing_field', missing), ('not_dict', [])])
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error('optimized Python is excluded from this evidence runner')
    out = Path(args.out).resolve()
    allowed = (LAB / 'results').resolve()
    if out == allowed or allowed not in out.parents:
        parser.error('output must be a new directory under this lab/results')
    if out.exists():
        parser.error('output already exists; refusing to overwrite evidence')
    source = LAB / 'frontend-plan-inputs-v1.json'
    frozen = json.loads(source.read_text(encoding='utf-8'))
    out.mkdir(parents=True, exist_ok=False)
    (out / 'authored-inputs.json').write_bytes(source.read_bytes())
    report = {'scope': 'author phoneme planning fixtures; no G2P/model/audio execution',
              'started_at': datetime.now(timezone.utc).isoformat(),
              'python': platform.python_version(),
              'inputs': identity(source),
              'sources': [identity(LAB / n) for n in ('frontend_plan.py', 'frontend_plan_probe.py')],
              'cases': [], 'rejections': []}
    plans = []
    failed = False
    for case in frozen['cases']:
        row = {'id': case['id'], 'passed': False}
        try:
            before = copy.deepcopy(case['payload'])
            actual = plan_phonemes(case['payload'])
            plans.append({'id': case['id'], 'result': actual})
            require(case['payload'] == before, 'no input mutation')
            verify_plan(case['payload'], case['expected'], actual)
            row['passed'] = True
        except Exception:
            failed = True
            row['failure'] = traceback.format_exc()
        report['cases'].append(row)
    for name, payload in malformed_cases(frozen['cases'][0]['payload']):
        row = {'name': name, 'passed': False}
        try:
            plan_phonemes(payload)
        except ValueError as exc:
            row.update(passed=True, actual_exception=type(exc).__name__, message=str(exc))
        except Exception:
            row['failure'] = traceback.format_exc()
        if not row['passed']:
            failed = True
        report['rejections'].append(row)
    report['passed'] = not failed
    for name, obj in [('plans.json', plans), ('report.json', report)]:
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': not failed, 'cases': len(report['cases']),
                      'rejections': len(report['rejections']), 'out': str(out)}, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
