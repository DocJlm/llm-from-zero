"""Recheck saved model outputs using the unmodified Lab85 validator."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / 'labs/85-structured-output'
sys.path.insert(0,str(LAB))
from validate import inspect_answer, Draft202012Validator


def check(folder):
    plan = json.loads((folder/'plan.json').read_bytes())
    for name,digest in plan['inputs'].items():
        if sha256((LAB/name).read_bytes()).hexdigest() != digest:
            raise ValueError(name+' changed')
    task = json.loads((LAB/'task.json').read_bytes())
    validator = Draft202012Validator(json.loads((LAB/'schema.json').read_bytes()))
    report = {}
    for label in plan['order']:
        record = json.loads((folder/(label+'.json')).read_bytes())
        if record['condition'] != label:
            raise ValueError('Mismatched condition')
        if record.get('http') != 200:
            report[label] = dict(http=record.get('http'),state='request_failed')
            continue
        choice, = json.loads(record['body'])['choices']
        answer = choice['message']['content'].encode()
        result = inspect_answer(answer,choice['finish_reason'],validator,task)
        report[label] = dict(answer_sha256=sha256(answer).hexdigest(),answer_bytes=len(answer),
                             finish_reason=choice['finish_reason'],state=result['application_state'],
                             checks={name:row['status'] for name,row in result['layers'].items()},
                             failures=[err for row in result['layers'].values() for err in row['errors']])
    return report


if __name__ == '__main__':
    print(json.dumps(check(HERE/'part15-structured-record'),indent=2,ensure_ascii=False))
