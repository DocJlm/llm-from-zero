"""Join eleven re-read papers to the historical coverage audit."""
from importlib import import_module
import sys
from part17_reader_zip import HERE,read,digest

older=import_module('length-review-20261228-versions')
historical=older.historical
PIN='74b3c7728eb736d265fe6f2c5cb0bc0d5f83c58b'
END='b9cb227e5bcb14610b1d0a6f46962fed6266f7ac'
STEM='reading-weights-20261228'
BATCHES=["translation-mixing-20261228","speech-time-20261228","edit-pairs-20261228"]


def audit():
    seen,remaining,revised=older.audit()
    for key,sha in revised.items():
        assert historical.page_sha(PIN,key)==sha==historical.page_sha(END,key)
    before,after=[read(HERE/(STEM+'-'+side+'.json')) for side in ('before','after')]
    assert before['source']==after['source']==PIN
    assert before['program']==after['program']==digest(HERE/(STEM+'.mjs'))
    assert before['titles']==after['titles']==560 and after['targets']==92
    assert before['serial']==read(HERE/'length-review-20261228-after.json')['serial']
    assert before['documents']==9710 and after['documents']==9722
    assert len(after['rows'])==44 and all(x['rank']==1 for x in after['rows'])
    assert all(x['hits']==0 for x in before['rows'][-12:])
    index={r['path']:r for r in after['checked']}
    assert len(index)==len(before['checked'])==11
    for old in before['checked']:
        item=index[old['path']]
        assert old['questions']==item['questions']==6 and item['before']==old['before']
        assert old['after']==item['after'] and item['headings']>old['headings']
    probes=[]
    for batch in BATCHES:
        config=HERE/(batch+'-probes.json')
        replay=read(HERE/(batch+'-render.json'))
        assert replay['program']==digest(HERE/'paper-render-20261228.mjs')
        assert replay['queries']==digest(config)
        probes.extend((q,'/llm-from-zero/zh-cn/papers/'+t) for q,t in read(config)['terms'])
        assigned=set()
        for stem in read(config)['programs']:
            source=read(HERE/(stem+'.json'))
            assert source['program']==digest(HERE/(stem+'.py'))
            assert source['helper']==digest(HERE/'paper_inputs_20261228.py')
            for path,sha in source['pages'].items():
                change=replay['entries'][path]
                assert change['review']==stem and change['author']==source['author']
                assert sha==historical.page_sha(historical.BASE,path)==historical.page_sha(PIN,path)
                assert sha==historical.page_sha(source['author'],path)==change['before']
                assert change['after']==historical.page_sha(END,path)!=sha
                item=index.pop(path)
                for field in ('before','after','normal','search','questions'):
                    assert item[field]==change[field],(path,field)
                key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
                assert key in remaining and key not in seen
                seen[key]=(batch,STEM+'-after')
                remaining.remove(key)
                revised[path]=change['after']
                assigned.add(path)
        assert assigned==set(replay['entries'])
    assert not index and probes==[(x['query'],x['target']) for x in after['rows'][-12:]]
    example=read(HERE/'stop-preview-20261228.json')
    assert example['program']==digest(HERE/'stop-preview-20261228.py')
    assert example['released'] and example['fixtureOnly'] and not example['uploaded']
    for path,identity in example['files'].items():
        assert historical.page_sha(END,path)==identity
    visits=example['visits']
    assert len(visits['cases'])==48 and len(visits['sizes'])==8 and not visits['errors']
    assert len(remaining)==18 and all(k.startswith('papers/') for k in remaining)
    assert len(seen)==68 and sum(k.startswith('papers/') for k in seen)==44
    print('44 paper and 24 lab records located, 18 papers to trace')
    return seen,remaining,revised


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('unexpected argument')
    evidence,remaining,_=audit()
    if sys.argv[1:]:
        for key in remaining:print(key)
    else:
        for key,(review,version) in sorted(evidence.items()):print(key,review,version)
