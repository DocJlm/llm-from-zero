"""Replay the six inspected model outputs against the original cup-function contracts."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Only the four reviewed literal outputs from this fixed run may be executed here.
REVIEWED = {'', 'count = 0', 'return [cup for cup in cups if cup not in broken]',
            ' return [cup for cup in cups if cup not in broken]'}


def assess():
    samples = json.loads((HERE/'generated.json').read_bytes())
    cases = {c['id']:c for c in json.loads((HERE/'cases.json').read_bytes())}
    encodings = json.loads((HERE/'encodings.json').read_bytes())
    results = []
    for record in samples['records']:
        case = cases[record['case']]
        line = record['output']
        assert line in REVIEWED
        assert record['evaluated']==len(record['input_ids'])
        assert record['predicted']==len(record['tokens'])
        assert record['stopping_word']=='\n' and record['stop_type']=='word'
        if record['mode']=='prefix':
            assert record['input_text']==case['prefix']
        else:
            row = next(e for e in encodings if e['model']=='starcoder2-3b' and e['case']==case['id']
                       and e['native']==(record['mode']=='native'))
            assert record['input_ids']==row['ids']
        source = case['prefix']+line+case['suffix']
        try:
            program = compile(source,'<recorded cup function>','exec')
        except SyntaxError as exc:
            report = dict(syntax=type(exc).__name__,tests=[],passed=0)
        else:
            namespace = {'__builtins__':{'max':max}}
            exec(program,namespace)
            tests = []
            for a,b,wanted in case['tests']:
                try:
                    actual = namespace['remaining'](a,b)
                except (TypeError,NameError) as exc:
                    tests.append(dict(input=[a,b],display=type(exc).__name__,passed=False))
                else:
                    tests.append(dict(input=[a,b],display=repr(actual),
                                      passed=json.loads(json.dumps(actual))==wanted))
            report = dict(syntax='ok',tests=tests,passed=sum(t['passed'] for t in tests))
        results.append(dict(case=case['id'],mode=record['mode'],**report))
    assert len(results)==6 and {(r['case'],r['mode']) for r in results}=={
        (id,mode) for id in cases for mode in ('native','prefix','misspelled')}
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true',help='重新保存固定记录的测试结果')
    args=parser.parse_args()
    results=assess()
    path=HERE/'generation-tests.json'
    if args.write:
        path.write_bytes((json.dumps(results,indent=2)+'\n').encode())
    else:
        assert results==json.loads(path.read_bytes())
    print(json.dumps(results,indent=2))
