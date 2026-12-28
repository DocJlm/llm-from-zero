"""Join the last 15 unmatched paper entries to the frozen page-note inventory."""
from importlib import import_module
import sys
from part17_reader_zip import HERE,read,digest

older=import_module('sampling-search-20261228-versions')
historical=older.historical
PIN='6dd4555addba0aca41784b24ce72b944dbd96860'
END='0f84c2472c38258b1d1b60179fc9757e620ec434'
STEM='paper-trace-20261228'
BATCHES=["block-and-picture-20261228","surface-and-motion-20261228","seedance-editions-20261228","three-world-reports-20261228","gemini-comparisons-20261228"]
RENDERERS=['paper-render-20261228','paper-render-lines-20261228','seedance-catalog-20261228',
           'paper-render-lines-20261228','paper-render-lines-20261228']


def audit():
    seen,remaining,revised=older.audit()
    inputs={k for k in remaining}
    assert len(inputs)==15 and len(seen)==71
    for key,sha in revised.items():
        assert historical.page_sha(PIN,key)==sha==historical.page_sha(END,key)
    before,after=[read(HERE/(STEM+'-'+side+'.json')) for side in ('before','after')]
    assert before['source']==after['source']==PIN
    assert before['program']==after['program']==digest(HERE/(STEM+'.mjs'))
    assert before['titles']==after['titles']==560 and after['targets']==92
    assert before['serial']==read(HERE/'sampling-search-20261228-after.json')['serial']
    assert before['documents']==9725 and after['documents']==9742
    assert len(after['rows'])==64 and all(x['rank']==1 for x in after['rows'])
    pages={r['path']:r for r in after['checked']}
    assert len(pages)==len(before['checked'])==15
    for old in before['checked']:
        page=pages[old['path']]
        assert old['questions']==page['questions']==6
        assert old['before']==page['before']!=page['after']==old['after']
        assert page['headings']>old['headings']
    terms=[]
    for stem,renderer in zip(BATCHES,RENDERERS,strict=True):
        config=HERE/(stem+'-probes.json')
        data=read(config)
        report=read(HERE/(stem+'-render.json'))
        assert report['program']==digest(HERE/(renderer+'.mjs'))
        assert report['queries']==digest(config)
        name,=data['programs']
        source=read(HERE/(name+'.json'))
        assert source['program']==digest(HERE/(name+'.py'))
        assert source['helper']==digest(HERE/'paper_inputs_20261228.py')
        if 'locators' in source['checks']:
            assert source['checks']['locators']==digest(HERE/'selected_pages_20261228.py')
        assert set(source['pages'])==set(report['entries'])
        for path,sha in source['pages'].items():
            row=pages.pop(path)
            key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
            assert key in inputs and key in remaining and key not in seen
            assert sha==historical.page_sha(historical.BASE,path)==row['before']
            assert sha==historical.page_sha(PIN,path)==historical.page_sha(source['author'],path)
            assert row['after']==historical.page_sha(END,path)
            record=report['entries'][path]
            assert record['review']==name and record['author']==source['author']
            for field in ('before','after','normal','search','questions'):
                assert record[field]==row[field],(path,field)
            assert row['headings']-next(x['headings'] for x in before['checked'] if x['path']==path)==len(record['extra'])
            revised[path]=row['after']
            remaining.remove(key)
            seen[key]=(stem,STEM+'-after')
        if 'originals' in data:
            master='docs/.vitepress/theme/data/catalog.json'
            idx=report['index']
            assert idx['verified']==560 and idx['updated']==['papers/seedance','papers/seedance-audio-video']
            assert historical.page_sha(PIN,master)==idx['before']!=idx['after']==historical.page_sha(END,master)
        terms.extend((q,'/llm-from-zero/zh-cn/papers/'+t) for q,t in data['terms'])
    assert not pages and not remaining and len(seen)==86
    assert len(terms)==17 and terms==[(r['query'],r['target']) for r in after['rows'][-17:]]
    assert sum(k.startswith('papers/') for k in seen)==62
    assert sum(k.startswith('labs/') for k in seen)==24
    print('62 papers and 24 labs have records. No open entries in this historical list.')
    return seen,remaining,revised


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('unexpected argument')
    evidence,remaining,_=audit()
    if sys.argv[1:]:
        for key in remaining:print(key)
    else:
        for key,(review,version) in sorted(evidence.items()):print(key,review,version)
