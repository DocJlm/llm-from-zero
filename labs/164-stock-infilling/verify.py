"""Check the saved experiment by re-reading the records and reproducing the fit."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiment import Card, EVENTS, score
from run import run


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def verify(directory):
    summary = load(directory/'summary.json')
    split = load(directory/'split.json')
    manifest = load(directory/'manifest.json')
    expected_files = {'predictions.jsonl', 'split.json', 'summary.json'}
    require(set(manifest['outputs']) == expected_files, 'Missing or unexpected output names')
    for name in expected_files:
        require(sha256((directory/name).read_bytes()).hexdigest() == manifest['outputs'][name], name)
    require([len(split[s]) for s in ('train','dev','test')] == [48,12,12], 'Unexpected split sizes')
    require(sorted(split['train'] + split['dev'] + split['test']) == list(range(72)), 'Split overlap or missing parent')
    rows = [json.loads(line) for line in (directory/'predictions.jsonl').read_bytes().splitlines()]
    groups = defaultdict(list)
    keys = set()
    for row in rows:
        key = tuple(row[k] for k in ('model','split','format','parent','event'))
        require(key not in keys and row['parent'] in split[row['split']], 'Unexpected or duplicate prediction')
        require(row['target'] == EVENTS[row['event']], 'Target changed')
        keys.add(key)
        groups[key[:3]].append(row)
    require(len(rows) == 1152 and len(groups) == 24, 'Incomplete prediction grid')
    for name, model in summary['models'].items():
        for m in model['measurements']:
            group = groups[name, m['split'], m['format']]
            require(len(group) == m['examples'] == 48, 'Incomplete evaluation group')
            require(Counter(r['target'] for r in group) == {'+':24, '-':24}, 'Unbalanced target distribution')
            require(sum(r['first'] == r['target'] for r in group) == m['first_symbol_correct'], 'Wrong numerator')
            if m['format'] != 'ar':
                require(sum(r['ended'] and r['behavior'] for r in group) == m['behavior_and_ended'], 'Wrong join count')
    for event, correct, wrong in [('入库','+','-'),('出库','-','+')]:
        sample = Card(5, event, 6)
        require(score(sample, correct) == {'exact':True, 'parses':True, 'behavior':True}, 'Exact positive control')
        require(score(sample, correct+' +') == {'exact':False, 'parses':True, 'behavior':True}, 'Equivalent spelling')
        require(score(sample, wrong) == {'exact':False, 'parses':True, 'behavior':False}, 'Wrong sign')
        require(not score(sample, '(')['parses'], 'Malformed expression')
        require(not score(sample, '+ abs(1) +')['behavior'], 'Unlisted call must not be evaluated')
    with TemporaryDirectory() as tmp:
        replay = Path(tmp)/'replay'
        run(replay)
        for name in expected_files | {'manifest.json'}:
            require((directory/name).read_bytes() == (replay/name).read_bytes(), 'Replay mismatch in '+name)
    return {'predictions':len(rows), 'groups':len(groups), 'parents':72, 'exact_replay':True, 'scorer_controls':10}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(args.directory)))
