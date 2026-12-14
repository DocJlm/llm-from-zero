"""Run reader searches on the local rehearsal and record decoded resources separately from timing."""
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE,digest,read,write

preview=import_module('physical-http-20261214')
review=import_module('check-calls-browser-20261214')


def run(out,cli):
    stage,=out.glob('pages-*')
    info=read(out/'calls-search.json')
    assert info['script']==digest(HERE/'check-calls-search-20261214.mjs')
    assert info['previous']==digest(HERE/'reader-site-review-20261214.json')
    assert info['current']['manifest']==digest(stage/'manifest.json')
    assert info['current']['commit']==review.PIN
    assert info['queries']==758 and info['targets']==92 and info['resourcesChecked']==4
    assert not info['changedTargets'] and not info['unrouted']
    assert info['empty']==info['previouslyEmpty'] and len(info['empty'])==3
    targets=info['extra']
    assert len(targets)==5 and all(t['hits']==1 and len(t['top'])==1 for t in targets)
    ids=[t['top'][0] for t in targets]
    assert len(set(ids))==2 and all(k.endswith('#missing-test-call') for k in ids[:3])
    assert all(k.endswith('#_6-5-通过指定测试-不等于证明全部输入正确') for k in ids[3:])
    assert all(not d['drop'] and not d['first16Changed'] and set(d['add'])<=set(ids) for d in info['deltas'])
    js=Path(__file__).with_suffix('.js')
    context=dict(base=f'http://127.0.0.1:{preview.PORT}/llm-from-zero/',targets=targets)
    run=out/'find-reader.js'
    run.write_text(js.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(context)),encoding='utf8')
    with preview.serve(out,stage/'pages'):
        report=preview.cli_run.exercise(str(cli),run)
    assert not report['errors'],report['errors']
    scripts={p.relative_to(stage/'pages').as_posix():p.stat().st_size for p in (stage/'pages/assets').rglob('*.js')}
    large=dict(sorted(((p,n) for p,n in scripts.items() if n>500000),key=lambda x:-x[1]))
    index,=[p for p in large if '@localSearchIndexroot.' in p]
    assert digest(stage/'pages'/index)==info['current']['index']
    assert [r['width'] for r in report['visits']]==[320,1280]
    for r in report['visits']:
        assert sorted(v['i'] for v in r['actual'])==list(range(5))
        assert all(v['id']==ids[v['i']].split('#')[1] for v in r['actual'])
        print(r['width'],r['start'],r['after'])
    write(Path(__file__).with_suffix('.json'),dict(validator=digest(Path(__file__)),browser=digest(js),
        query=info,checks=report,jsFiles=len(scripts),largerThan500000Bytes=large))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
