"""Preserve the two reproducible failures of the first preview before temporary cleanup."""
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE,read,write,digest

SELF=Path(__file__).resolve()
PIN='ece3e81a8c1e71fbe3fd9711b60775e41ffb9c8e'


def record(work):
    site,=work.glob('pages-*')
    stamp=read(work/'build.json')
    assert stamp['source']==PIN and not stamp['uploaded']
    assert stamp['manifest']==digest(site/'manifest.json')
    pages=site/'pages'
    checker=import_module('repeat-trials-20261226-review')
    anchors={p.relative_to(pages).with_suffix('').as_posix() for p in (pages/'zh-cn').rglob('*.html')}
    assert len(anchors)==560
    try:
        checker.check_links(pages,anchors)
    except AssertionError as problem:
        total,errors=problem.args[0]
        assert total==1 and errors==[('/llm-from-zero/zh-cn/models/smolvlm',
            '/llm-from-zero/zh-cn/labs/crop-coordinates','沿着裁切顺序换算一次')]
        missing=errors[0]
    else:raise AssertionError('Expected one broken anchor in this pinned edition')
    s=read(work/'probe-adjustments.json')
    before,after=s['moves'][-1]
    assert before['width']==after['width']==272 and before['scroll']==274 and after['scroll']==272
    assert s['errors']==[] and len(s['shapes'])==16
    assert 'margin:0;box-sizing:border-box' in (work/'probe-display.js').read_text('utf8')
    summary=dict(build=stamp,uploaded=False,passed=False,missingAnchor=missing,
        checker=digest(Path(checker.__file__)),script=digest(SELF),
        control=dict(viewport=320,font=17,original=before,temporaryAdjustment=after),
        temporaryCSS=True,images={f:digest(work/f) for f in ('weight-390.png','probe-weight-390.png','probe-precision-320.png')})
    for task,meta in stamp['logs'].items():
        assert meta['exit']==0 and meta['log']==digest(work/(task+'.log'))
    if (work/'visual-search.json').is_file():
        extra=read(work/'visual-search.json')
        assert extra['manifest']==stamp['manifest']
        summary['searchBefore']=extra['more']
    print('FAILED PREVIEW',missing,before,after)
    write(work/'failure.json',summary)
    (work/'failure.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    record(Path(sys.argv[1]).resolve(strict=True))
