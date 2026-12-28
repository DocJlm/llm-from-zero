"""Check the three corrected papers and the new handout against the previous coverage."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import HERE,read,digest

older=import_module('reading-weights-20261228-versions')
historical=older.historical
PIN='9a0e4f5af623a92479fefea140f25a0c6911f855'
END='6a16ab21642d4cc94a48dc0c512c6103aefbbe46'
STEM='sampling-search-20261228'


def audit():
    seen,remaining,revised=older.audit()
    before,after=[read(HERE/(STEM+'-'+side+'.json')) for side in ('before','after')]
    assert before['source']==after['source']==PIN
    assert before['program']==after['program']==digest(HERE/(STEM+'.mjs'))
    assert before['titles']==after['titles']==560 and after['targets']==92
    assert before['serial']==read(HERE/'reading-weights-20261228-after.json')['serial']
    assert before['documents']==9722 and after['documents']==9725
    assert len(after['rows'])==47 and all(x['rank']==1 for x in after['rows'])
    pages={r['path']:r for r in after['checked']}
    assert len(pages)==len(before['checked'])==4
    for prior in before['checked']:
        row=pages[prior['path']]
        for f in ('questions','before','after'):assert row[f]==prior[f]
        assert row['before']==historical.page_sha(PIN,row['path'])
        assert row['after']==historical.page_sha(END,row['path'])
    lab='docs/zh-cn/labs/glmv-curriculum-sampling.md'
    for key,sha in revised.items():
        assert historical.page_sha(PIN,key)==sha
        if key!=lab:assert historical.page_sha(END,key)==sha
    handout=read(HERE/'glmv-handout-20261228.json')
    assert handout['program']==digest(HERE/'glmv-handout-20261228.py')
    assert handout['base']==PIN and handout['released'] and handout['negativeChecks']==2
    assert pages[lab]['before']==handout['before'] and pages[lab]['after']==handout['page']
    assert handout['paper']==pages['docs/zh-cn/papers/glmv.md']['after']
    assert handout['current']==historical.page_sha(END,'docs/public/labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v3.zip')
    pages.pop(lab)
    revised[lab]=handout['page']
    batch='sampling-coverage-20261228'
    rendered=read(HERE/(batch+'-render.json'))
    assert rendered['program']==digest(HERE/'paper-render-20261228.mjs')
    assert rendered['queries']==digest(HERE/(batch+'-probes.json'))
    probe=read(HERE/(batch+'-probes.json'))
    terms=[(q,'/llm-from-zero/zh-cn/papers/'+t) for q,t in probe['terms']]
    assert terms==[(x['query'],x['target']) for x in after['rows'][-3:]]
    program,=probe['programs']
    source=read(HERE/(program+'.json'))
    assert source['program']==digest(HERE/(program+'.py')) and source['author']==PIN
    assert source['helper']==digest(HERE/'paper_inputs_20261228.py')
    assert source['checks']['archiveReader']==digest(HERE/'lab_archive_20261228.py')
    assert source['checks']['released'] and all(v['byteMatch'] for v in source['checks']['packages'].values())
    for path,sha in source['pages'].items():
        key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
        assert key in remaining and key not in seen
        assert sha==historical.page_sha(historical.BASE,path)==pages[path]['before']
        row=pages.pop(path)
        item=rendered['entries'][path]
        assert item['review']==program and item['questions']==6 and item['author']==PIN
        assert all(item[k]==row[k] for k in ('before','after','questions','normal','search'))
        seen[key]=(batch,STEM+'-after')
        revised[path]=item['after']
        remaining.remove(key)
    assert not pages and len(seen)==71 and len(remaining)==15
    assert sum(k.startswith('labs/') for k in seen)==24
    print('47 paper and 24 lab records located, 15 papers to trace')
    return seen,remaining,revised


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('unexpected argument')
    evidence,remaining,_=audit()
    if sys.argv[1:]:
        for key in remaining:print(key)
    else:
        for key,(review,version) in sorted(evidence.items()):print(key,review,version)
