"""Recompute the published CPU sheet from its saved responses and item judgments."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK = HERE.parents[1] / 'labs/82-task-evaluation'


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def score(sheet):
    plan = json.loads((sheet / 'plan.json').read_bytes())
    for name, digest in plan['hashes'].items():
        verify(sha256((PACK / name).read_bytes()).hexdigest() == digest, name)
    cases = [json.loads(line) for line in (PACK / 'cases.jsonl').read_bytes().splitlines()]
    grades = json.loads((sheet / 'grades.json').read_bytes())['rows']
    ids = plan['items']
    verify([r['item_id'] for r in cases] == ids == [g['item_id'] for g in grades], 'roster mismatch')
    counts = {}
    for case, grade in zip(cases, grades):
        item = case['item_id']
        attempt = json.loads((sheet / (item + '.json')).read_bytes())
        verify(attempt['item_id'] == item and attempt['request'] == dict(plan['request_defaults'], messages=case['messages']), item)
        response = json.loads(attempt['body'])
        choice, = response['choices']
        message = choice['message']
        answer = message['content']
        verify(sha256(answer.encode()).hexdigest() == grade['answer_sha256'], item + ' answer changed')
        delivered = (attempt['http'] == 200 and 'error' not in response and message['role'] == 'assistant'
                     and bool(answer.strip()) and choice['finish_reason'] == 'stop')
        criteria = grade['criteria']
        verify(len(criteria) == 3 and all(type(v) is bool for v in [*criteria, grade['substantive_error'], grade['quality_pass']]), item)
        passed = all(criteria) and not grade['substantive_error']
        verify(passed == grade['quality_pass'], item + ' inconsistent judgment')
        counts.setdefault(case['task_id'], Counter()).update(planned=1, complete=int(delivered),
                passed=int(passed), effective=int(delivered and passed))
    total = sum(counts.values(), Counter())
    macro = sum(Fraction(t['effective'], t['planned']) for t in counts.values()) / len(counts)
    return dict(tasks=counts, total=total, micro=str(Fraction(total['effective'],total['planned'])), macro=str(macro))


if __name__ == '__main__':
    print(json.dumps(score(HERE / 'part14-cpu-sheet'), ensure_ascii=False, indent=2))
