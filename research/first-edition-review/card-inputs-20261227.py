"""Measure the four distinct proposals displayed by the card-inputs exercise."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'labs/86-limited-tools'
OUTPUT = ROOT / 'docs/.vitepress/theme/data/card-inputs.json'
sys.path.insert(0, str(LAB))
import replay


def measure():
    cfg, _ = replay.load_inputs()
    task = cfg['task.json']
    assert (task['card_id'], task['card_version']) == ('C01', 'card-v1')
    rows = []
    for i, (card, version) in enumerate(product(('C01', 'C02'), ('card-v1', 'card-v2')), 1):
        args = dict(card_id=card, version=version)
        proposal = dict(kind='tool_call', call_id='call_lookup_1', tool='get_course_card', arguments=args)
        raw = json.dumps(proposal, separators=(',', ':'))
        row = dict(scenario_id=f'T{90+i}', origin='authored_proposals', description='单独核一份查卡提议',
                   environment={}, budget_overrides={}, repeat_runs=1, steps=[dict(raw_proposal=raw, control={})])
        runner = replay.Runner(task, cfg['cards.json'], cfg['parameters.json'], cfg['answer.schema.json'],
                               row, f'compare-{i}')
        runner.parameters[proposal['tool']].validate(args)
        stored = {}

        def save(index, data):
            stored[index] = data
            return f'memory/{index}'

        result = runner.run(save)
        event, = result['events']
        assert stored == {1: raw.encode()} and not event['replayed']
        assert event['raw']['sha256'] == sha256(raw.encode()).hexdigest()
        calls = result['counts']['tool_body_calls']
        assert result['counts']['replays'] == 0 and result['counts']['proposals_processed'] == 1
        assert calls == int(i == 1) == result['counts']['tool_body_returns']
        expected = ('ok', 'task_version_mismatch', 'task_card_not_allowed', 'task_card_not_allowed')[i-1]
        assert event['code'] == expected
        assert event['admission']['status'] == ('allowed' if calls else 'rejected')
        assert event['execution']['status'] == ('succeeded' if calls else 'not_started')
        assert event['source_id'] == ('course-card:C01@card-v1' if calls else None)
        rows.append(dict(**args, code=event['code'], status=event['execution']['status'], calls=calls,
                         source=event['source_id'], proposal_sha256=event['raw']['sha256']))
    return dict(task=task['task_id'], runner_sha256=sha256((LAB / 'replay.py').read_bytes()).hexdigest(), rows=rows)


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--write']):
        raise SystemExit('Run without -O. Use --write only to regenerate the four fixed results.')
    data = measure()
    if sys.argv[1:]:
        OUTPUT.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())
    assert json.loads(OUTPUT.read_bytes()) == data
    print([(r['card_id'], r['version'], r['code'], r['calls']) for r in data['rows']])
