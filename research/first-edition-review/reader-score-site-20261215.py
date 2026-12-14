"""Verify the four changed lab bodies, the new search hits, and the files behind all reader links."""
from pathlib import Path
from importlib import import_module
import json
import sys

from part17_reader_zip import HERE,ROOT,read,write,digest

preview=import_module('physical-http-20261214')
before=import_module('reader-site-review-20261214')
scores=import_module('reader-156-157-check-20261215')
prior=import_module('reader-144-145-review-20261215')
PIN='00d977c0be576f7a8b88205b07af47ec58fdb536'


def check(work,old,cli):
    out,=work.glob('pages-*')
    prev,=old.glob('pages-*')
    build=read(work/'build.json')
    search=read(work/'reader-score-search.json')
    assert build['source']==search['current']['commit']==PIN
    assert build['manifest']==search['current']['manifest']==digest(out/'manifest.json')
    assert search['before']['manifest']==digest(prev/'manifest.json')
    assert search['script']==digest(HERE/'reader-score-search-20261215.mjs')
    assert build['code']==0 and not build['uploaded']
    assert digest(work/'build.log')==build['log'] and digest(work/'samples.jsonl')==build['samples']
    assert search['queries']==758 and search['targets']==92 and search['extraChecked']==9
    assert not search['unrouted'] and not search['changedTargets'] and search['empty']==search['previouslyEmpty']
    for change in search['deltas']:
        if change['first16Changed']:
            assert change['prior'][0]==change['current'][0]
        for item in change['drop']+change['add']:
            assert item.split('#')[0].split('/')[-1] in ('proof-population','expert-cache','reservation-translation','warehouse-route')
    expected=['score-controls','two-test-sets','pause-after-one-round','compare-runs','quantized-reader','resume-sft']
    assert [r['top'][0].split('#')[-1] for r in search['extra']]==expected
    data=read(out/'manifest.json')
    assert not data['uploaded'] and len(data['release'])==29 and len(data['historicalOnly'])==20
    moved={r['path']:r for r in data['release']}
    active=(ROOT/'docs/public/labs/archive-checksums.txt').read_text(encoding='utf8').splitlines()
    verified=0
    for line in active:
        h,p=line.split('  ',1)
        f=out/'pages'/p
        if p in moved:
            assert not f.exists() and moved[p]['sha256']==h
            f=out/'release'/moved[p]['name']
        assert digest(f)==h,p
        verified+=1
    assert verified==198 and all(not (out/'pages'/r['path']).exists() for r in data['historicalOnly'])
    paths=[{p.relative_to(d/'pages').as_posix() for p in (d/'pages/zh-cn').rglob('*.html')} for d in (prev,out)]
    assert len(paths[0])==556 and paths[0]==paths[1]
    changed=[k for k in sorted(paths[0]) if before.main_body(prev/'pages'/k)!=before.main_body(out/'pages'/k)]
    pages=[r.PAGE for r in prior.runners]+[scores.A,scores.B]
    assert changed==sorted('zh-cn/labs/'+p.stem+'.html' for p in pages),changed
    print('verified',verified,'changed',changed,flush=True)
    lesson=HERE/'reader-156-157-check-20261215.json'
    evidence=read(lesson)
    replay=HERE/'reader-144-145-review-20261215.json'
    programs=[]
    for driver in prior.runners:
        assert read(replay)['results'][driver.ID]['lesson']==digest(driver.PAGE)
        programs.append(driver.blocks())
    examples=[]
    for page,key,_,_,_ in scores.TASKS:
        program,blocks=scores.blocks(page)
        assert digest(page)==evidence['lesson']['code'][key]['page']
        wanted=[]
        for lab,name,pin in scores.runner.PINS.values():
            if lab.endswith(page.stem):
                rel='labs/'+lab+'/'+name
                assert pin+'  '+rel in active
                target=moved[rel]['url'] if rel in moved else '/llm-from-zero/'+rel
                assert target in (out/'pages/zh-cn/labs'/(page.stem+'.html')).read_text('utf8')
                wanted.append(name)
        examples.append(dict(program=program.decode(),commands=sum(blocks,[]),zips=sorted(wanted)))
    base=f'http://127.0.0.1:{preview.PORT}/llm-from-zero/zh-cn/labs/'
    def exercise(program,**params):
        config=dict(work=work.as_posix(),base=base,**params)
        js=work/program.name
        js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
        report=preview.cli_run.exercise(str(cli),js)
        assert not report['errors'],report['errors']
        assert [(v['width'],v['dark']) for v in report['visits']]==[(320,True),(1280,False)]
        for row in report['visits']:
            row['shots']={name:digest(work/name) for name in row['shots']}
        return dict(script=digest(program),checks=report)
    with preview.serve(work,out/'pages'):
        a=exercise(Path(__file__).with_suffix('.js'),targets=search['extra'],examples=examples)
        b=exercise(HERE/'reader-144-145-site-20261215.js',programs=programs)
    write(Path(__file__).with_suffix('.json'),dict(script=digest(Path(__file__)),build=build,search=search,
        changed=changed,unchanged_main=556-len(changed),live_archives=verified,release=len(moved),
        excluded_history=len(data['historicalOnly']),inputs=[digest(lesson),digest(replay)],scores=a,training=b))
    print('reader checks finished')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    check(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
