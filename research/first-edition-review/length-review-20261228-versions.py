"""Verify review coverage on the frozen paper index and the post-edit page receipts."""
from importlib import import_module
import sys

from part17_reader_zip import HERE,read,digest

older=import_module('experiment-entries-20261228-versions')
historical=older.historical
PIN='286773a70258c58658fae631707833ed9761decb'
STEM='length-review-20261228'


def audit():
    seen,remaining,revised=older.audit()
    before,after=[read(HERE/(STEM+'-'+side+'.json')) for side in ('before','after')]
    assert before['source']==after['source']==PIN
    assert before['program']==after['program']==digest(HERE/(STEM+'.mjs'))
    assert before['titles']==after['titles']==560 and after['targets']==92
    assert len(after['rows'])==32 and all(x['rank']==1 for x in after['rows'])
    assert before['serial']==read(HERE/'experiment-entries-20261228-after.json')['serial']
    evidence={x['path']:x for x in after['checked']}
    assert len(evidence)==5
    for f in before['checked']:
        new=evidence[f['path']]
        assert f['questions']==new['questions']==6 and f['before']==new['before']
    for key,sha in revised.items():
        assert historical.page_sha(PIN,key)==sha
    for name in ('seed-budgets-20261228','length-averages-20261228'):
        row=read(HERE/(name+'.json'))
        assert row['program']==digest(HERE/(name+'.py')) and row['author']==PIN
        for path,sha in row['pages'].items():
            key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
            assert key not in seen and key in remaining
            assert historical.page_sha(historical.BASE,path)==sha==historical.page_sha(PIN,path)
            change=evidence[path]
            assert sha==change['before'] and sha!=change['after']
            seen[key]=(name,STEM+'-after')
            remaining.remove(key)
            revised[path]=change['after']
    example=read(HERE/'ruler-preview-20261228.json')
    assert example['probe']==digest(HERE/'ruler-preview-20261228.js')
    assert example['program']==digest(HERE/'ruler-preview-20261228.py')
    page='docs/zh-cn/papers/hunyuan-a13b.md'
    assert example['files'][page]==revised[page] and example['fixtureOnly'] and example['released']
    assert len(remaining)==29 and all(k.startswith('papers/') for k in remaining)
    assert len(seen)==57 and sum(k.startswith('papers/') for k in seen)==33
    print('33 paper and 24 lab records located, 29 papers to trace')
    return seen,remaining,revised


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('unexpected argument')
    evidence,remaining,_=audit()
    if sys.argv[1:]:
        for key in remaining:print(key)
    else:
        for key,(review,version) in sorted(evidence.items()):print(key,review,version)
