"""Compare saved example outputs offline. No predictions, scoring service or log upload."""
from hashlib import sha1, sha256
from fractions import Fraction
from pathlib import Path
import json
import re

HERE = Path(__file__).resolve()
RESEARCH = HERE.parents[1]
META = json.loads((RESEARCH / 'manifests/datawhalechina--hello-agents.json').read_bytes())
ROOT = RESEARCH.parent / '.references' / META['repository']
PREFIX = 'code/chapter12/template_output/'
EARLY = PREFIX + 'evaluation_reports/gaia_report_20251011_012648.md'
LATE = PREFIX + 'evaluation_results/gaia_official/'
GUIDE = LATE + 'SUBMISSION_GUIDE_20251011_015731.md'
RESULT = LATE + 'gaia_level1_result_20251011_015731.jsonl'
LESSON = 'docs/chapter12/第十二章 智能体性能评估.md'


def check():
    assert META['commit'] == 'b4aca1af44b7a492b4bfdec5aa100d556c65db54'
    files = {}
    for key, lines in [(EARLY, 38), (GUIDE, 90), (RESULT, 2), (LESSON, 2743)]:
        info, = [f for f in META['files'] if f['path'] == key]
        raw = (ROOT / key).read_bytes()
        assert len(raw) == info['bytes']
        assert sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() == info['blob_sha']
        digest = sha256(raw).hexdigest()
        if key == RESULT:
            assert digest == 'e5431482f855b4986ba7579c04f99c723b671d94faa12c28e6127683a6c2b0b0'
        else:
            assert digest == info['sha256']
        files[key] = raw.decode()
        assert len(files[key].splitlines()) == lines
    assert 'gaia_level1_result_*.jsonl' in files[LESSON].splitlines()[1504]
    assert Path(RESULT).name in files[GUIDE]
    assert '**精确匹配率**: 0.00%' in files[GUIDE]
    assert '**精确匹配率**: 50.00%' in files[EARLY]
    assert Path(RESULT).stem[-15:] == Path(GUIDE).stem[-15:] != Path(EARLY).stem[-15:]
    tuples = re.findall(r'^\| ([\da-f-]{36}) \| 1 \| (\d+) \| (\d+) \|', files[EARLY], re.M)
    rows = [json.loads(line) for line in files[RESULT].splitlines()]
    assert len(tuples) == len(rows) == 2
    assert all(set(r) == {'task_id', 'model_answer', 'reasoning_trace'} for r in rows)
    old = {key: answer for key, answer, _ in tuples}
    labels = {key: ref for key, _, ref in tuples}
    new = {r['task_id']: r['model_answer'] for r in rows}
    assert len(new) == len(old) == 2 and new.keys() == old.keys()
    assert all(new[key] != old[key] for key in old)
    assert all(r['reasoning_trace'].rstrip().endswith('FINAL ANSWER: ' + r['model_answer']) for r in rows)
    equal = [sum(answers[k] == labels[k] for k in labels) for answers in [old, new]]
    assert equal == [1, 0]
    first = rows[0]['reasoning_trace']
    assert all(n in first for n in ['363,104', '21.16', '17,159.86', '42.195', '40 seconds'])
    shown = Fraction(363104, 1) / Fraction('21.16')
    exact = Fraction(363104 * (3600 + 59*60 + 40), 3600) / Fraction('42.195')
    assert round(shown, 2) == Fraction('17159.92') and round(exact, 2) == Fraction('17162.95')
    assert all(round(v, -3) == int(rows[0]['model_answer']) for v in (shown, exact, Fraction('17159.86')))
    return dict(common_ids=len(old), changed_answers=sum(old[k] != new[k] for k in old),
                equal_to_early_labels=equal, hours_at_printed_speed=str(float(round(shown, 2))),
                hours_without_rounding_speed=str(float(round(exact, 2))), service_calls=0)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    print(json.dumps(check(), indent=2))
