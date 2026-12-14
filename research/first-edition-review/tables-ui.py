"""Compare the counting widget with fixed header facts, including chart geometry."""
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write


def cases():
    proof=read(ROOT/'research/manifests/handy-ollama-import-20261214.json')['evidence']['models'][0]
    for big in [False,True]:
        named=proof['stored'] if big else 16
        tied=proof['unique'] if big else 8
        for shared in [True,False]:
            unique=tied if shared else named
            note=(('原配置' if shared else '特意关掉') if big else ('也变成 3' if shared else '仍是 2'))
            yield dict(id=('qwen' if big else 'toy')+('-shared' if shared else '-separate'),
                       shared=shared,extra=big,ratio=(named-tied)/named,
                       size='Qwen1.5' if big else '四行小表',tie='共用一张表' if shared else '各用一张表',
                       formula='151,936 × 1,024 = 155,582,464' if big else '4 × 2 = 8',
                       named=f'{named:,}',unique=f'{unique:,}',delta=f'相差 {named-unique:,} 个数',note=note)


def run(work,kind,port,cli):
    assert kind in ['normal','pages'] and __debug__
    full=(work/(kind+'-preview.json')).exists()
    build=read(work/(kind+('-preview' if full else '')+'.json'))
    assert build['kind']==kind and not build['deployable'] and not build['uploaded']
    if full:
        engine=import_module('joined-book')
        engine.HEAD=build['commit']
        assert build['driver']==digest(HERE/'local-book-preview.mjs')
    else:
        assert build['driver']==digest(HERE/'tables-preview.mjs') and not build['completeSite']
        for path,expected in build['hashes'].items():
            assert digest(work/kind/path)==expected
    targets=read(HERE/'tables-search-cases.json')['targets'][-3:]
    data=dict(work=work.as_posix(),kind=kind,targets=targets,cases=list(cases()),
              base=f'http://127.0.0.1:{int(port)}/llm-from-zero/')
    program=HERE/'tables-ui.js'
    js=work/(kind+'-browser.js')
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(data)),encoding='utf8')
    if full:
        with engine.local(work,kind,port):
            report=import_module('kimi-sparse').exercise(cli,js)
    else:
        report=import_module('fraction-ui').partial(work,kind,port,cli,js)
    assert not report['errors'],report['errors'][:5]
    assert [r['width'] for r in report['results']]==[320,1280]
    for entry in report['results']:
        assert entry['dark']==(entry['width']==320) and entry['queries']==[t['query'] for t in targets]
        expected=[dict(named=s['named'],unique=s['unique'],bars=True) for s in data['cases']]
        assert entry['checked']==[dict(px=size,rows=expected) for size in (17,22)]
        entry['shots']={name:digest(work/name) for name in entry['shots']}
        assert len(entry['shots'])==6
        print(kind,entry['width'],entry['math'],entry['returnTo'],len(entry['shots']))
    label='full' if full else 'partial'
    source=build['commit'] if full else build['revision']
    write(HERE/f'tables-ui-{label}-{kind}.json',dict(
        revision=source,stamp=digest(work/(kind+('-preview' if full else '')+'.json')),
        report=report,script=digest(program),runner=digest(Path(__file__)),kind=kind,
        cases=len(data['cases']),full=full,uploaded=False))


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
