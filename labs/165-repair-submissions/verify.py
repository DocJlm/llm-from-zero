"""Independently check the recorded test verdicts, selector, and a clean CPU replay."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def verify(report):
    fixtures = {c['key']:c for c in json.loads((HERE/'cases.json').read_bytes())}
    rows = report['rows']
    assert len(rows) == len(fixtures) == report['issues']
    assert {r['issue'] for r in rows} == fixtures.keys()
    counts = dict.fromkeys(('first_resolved','delivered_resolved','any_in_consumed','any_of_three'), 0)
    used = total = 0
    for row in rows:
        issue = fixtures[row['issue']]
        tests = [(suite, args, want) for suite in ('visible','hidden') for args,want in issue[suite]]
        assert len(row['attempts']) == len(issue['attempts']) == 3
        verdicts = []
        consume = 3
        for i, a in enumerate(row['attempts'], 1):
            assert a['number'] == i and a['action'] == issue['attempts'][i-1][1]
            assert bool(a['diff'].strip()) == a['nonempty']
            assert [(t['suite'],t['inputs'],t['expected']) for t in a['tests']] == tests
            for t in a['tests']:
                assert t['pass'] == (type(t['actual']) is type(t['expected']) and t['actual']==t['expected'])
            passed = a['nonempty'] and all(t['pass'] for t in a['tests'])
            assert passed == a['resolved']
            verdicts.append(passed)
            if a['nonempty'] and a['action']=='finish':
                consume = min(consume, i)
        used += consume
        total += len(verdicts)
        assert row['consumed'] == list(range(1, consume+1))
        available = [a['number'] for a in row['attempts'][:consume] if a['nonempty']]
        choice = max(available, default=None)
        assert choice == row['submitted']
        metrics = (verdicts[0], bool(choice and verdicts[choice-1]), any(verdicts[:consume]), any(verdicts))
        for metric, value in zip(counts, metrics):
            assert row[metric] == value
            counts[metric] += value
    assert used == report['selected_protocol_runs'] and total == report['candidate_runs']
    assert counts == report['counts']
    return counts


if __name__ == '__main__':
    recorded = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'reference.json'
    data = json.loads(recorded.read_bytes())
    counts = verify(data)
    with tempfile.TemporaryDirectory(prefix='repair-replay-') as tmp:
        replay = Path(tmp)/'replay.json'
        subprocess.run([sys.executable,'-I','-B',str(HERE/'run.py'),'--out',str(replay)], check=True)
        assert json.loads(replay.read_bytes()) == data
    print(json.dumps({'counts':counts,'replay_equal':True,'reference_sha256':sha256(recorded.read_bytes()).hexdigest()}))
