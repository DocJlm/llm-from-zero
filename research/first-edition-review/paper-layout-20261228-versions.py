"""Reconcile the layout-only follow-up with the 86-entry paper/lab trace."""
from importlib import import_module
from part17_reader_zip import HERE,read,digest

trace=import_module('paper-trace-20261228-versions')
historical=trace.historical
END='9ce88fadccf04bbb80cba1f299ed8a36d107ccd0'
STEM='paper-layout-20261228'


def audit():
    seen,remaining,revised=trace.audit()
    before,after=[read(HERE/(STEM+'-'+side+'.json')) for side in ('before','after')]
    earlier=read(HERE/'paper-trace-20261228-after.json')
    assert before['source']==after['source']==trace.END
    assert before['program']==after['program']==digest(HERE/(STEM+'.mjs'))
    assert before['serial']==earlier['serial']
    assert before['documents']==after['documents']==9742
    assert after['titles']==560 and after['targets']==92 and after['priorQueries']==97
    assert len(after['rows'])==64 and all(x['rank']==1 for x in after['rows'])
    directory=read(HERE/'paper-directory-20261228.json')
    assert directory['base']==trace.END and directory['released'] and not directory['uploaded']
    assert directory['driver']==digest(HERE/'paper-directory-20261228.js')
    assert directory['program']==digest(HERE/'paper-directory-20261228.py')
    visits=directory['visits']
    assert not visits['errors'] and len(visits['questions'])==180 and len(visits['headings'])==34
    for key,sha in directory['files'].items():assert historical.page_sha(trace.END,key)==sha
    layout=read(HERE/'table-widths-20261228.json')
    assert layout['driver']==digest(HERE/'table-widths-20261228.js')
    assert layout['program']==digest(HERE/'table-widths-20261228.py')
    assert layout['base']==trace.END and layout['released']
    assert layout['prior']==digest(HERE/'paper-directory-20261228.json')
    assert layout['css']==historical.page_sha(END,'docs/.vitepress/theme/style.css')
    assert len(layout['checks'])==64 and len(layout['shots'])==9
    for c in layout['checks']:
        assert not c['errors'] and c['overflow']<=1
        assert all(v['cells']==0 and v['content']<=v['width']+1 for v in c['blocks'])
    revised=dict(revised)
    assert len(after['checked'])==len(before['checked'])==4
    for old,row in zip(before['checked'],after['checked'],strict=True):
        path=row['path']
        assert row['before']==revised[path]==old['before'] and row['after']==layout['current'][path]
        assert row['questions']==old['questions']==6 and row['headings']==old['headings']
        revised[path]=row['after']
    for path,sha in revised.items():assert historical.page_sha(END,path)==sha
    for path,sha in layout['current'].items():assert revised[path]==sha
    assert len(seen)==86 and not remaining
    print('Version and layout checks passed through',END)
    return seen,remaining,revised


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    audit()
