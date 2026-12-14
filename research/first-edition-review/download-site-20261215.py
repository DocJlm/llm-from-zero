"""Join local artifact delivery, search, and browser evidence for the same compiled resource lookup."""
from pathlib import Path
from importlib import import_module
import re
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

lookup=import_module('download-lookup-20261215')
body=import_module('reader-site-review-20261214').main_body
PIN='7c14d6d89f9226fca64f38ea4709da5888bd0315'


def run(old,out,work):
    before,=old.glob('pages-*')
    current,=out.glob('pages-*')
    stage=read(work/'stage-result.json')
    dev=read(work/'dev-result.json')
    assert stage['mode']=='stage' and dev['mode']=='dev'
    for key in ('pages','cases','samples','browser','script'):
        assert dev[key]==stage[key]
    assert stage['script']==digest(Path(lookup.__file__))
    assert stage['browser']==digest(Path(lookup.__file__).with_suffix('.js'))
    assert all(digest(ROOT/p)==h for p,h in stage['pages'].items())
    index=lookup.compile_lookup()
    assert len(index)==stage['cases']['distinct']==243
    for report in (stage,dev):
        assert not report['report']['errors']
        assert [(v['width'],v['dark']) for v in report['report']['runs']]==[(320,True),(1280,False)]
        for row in report['report']['runs']:
            assert row['offline']==(report is stage) and row['clearedDuringRead']
            assert len(row['checked'])==len(report['samples'])==11
            assert len(row['shots'])==5 and all(digest(work/f)==h for f,h in row['shots'].items())
            for key,kind,link in row['checked']:
                assert link.startswith('/llm-from-zero/zh-cn/')
                assert index.get(report['samples'][key],['unknown'])[0]==kind
    for a,b in zip(dev['report']['runs'],stage['report']['runs'],strict=True):
        assert a['checked']==b['checked']
    build=read(out/'build.json')
    transfer=read(out/'transport.json')
    package=read(out/'package/receipt.json')
    assert build==stage['build'] and package==transfer['prepared']
    assert build['source']==package['commit']==PIN and package['rehearsal']
    assert not any(r['uploaded'] for r in (build,package,transfer))
    assert build['manifest']==package['manifest_sha256']==digest(current/'manifest.json')
    assert build['code']==0 and build['git_objects']==package['git_objects']
    assert transfer['read_back']==package['tree_deployed'] and transfer['tests']==19
    assert digest(out/'package'/package['package'])==package['gzip_sha256']
    assert transfer['local_http_responses']==package['site']['remote']+1
    assert transfer['transferred']==package['gzip_bytes']+read(current/'manifest.json')['releaseBytes']
    assert package['site']['local']+package['site']['remote']==198
    for name in ('experiment-packages.txt','reader-versions.txt','BOOK-LICENSE.txt','THIRD_PARTY_NOTICES.txt'):
        assert (current/'pages/notices'/name).read_bytes()==(ROOT/'docs/public/notices'/name).read_bytes()
    search=read(out/'rehearsal-search.json')
    assert search['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert search['current']['manifest']==build['manifest']
    assert search['before']['manifest']==digest(before/'manifest.json')
    assert search['queries']==758 and search['targets']==92 and len(search['carried'])==15
    assert not search['changedTargets'] and not search['unrouted'] and not search['deltas']
    assert len(search['extra'])==3 and all(x['hits']==1 and x['top']==[
        '/llm-from-zero/zh-cn/resources/#check-lab-zip'] for x in search['extra'])
    groups=[{p.relative_to(d/'pages').as_posix() for p in (d/'pages/zh-cn').rglob('*.html')} for d in (before,current)]
    assert len(groups[0])==556 and groups[0]==groups[1]
    changed=[k for k in sorted(groups[0]) if body(before/'pages'/k)!=body(current/'pages'/k)]
    print('changed',len(changed),changed[:4],flush=True)
    assert changed==['zh-cn/resources/index.html']
    sizes=[]
    for d in (before,current):
        code=[p for p in (d/'pages/assets').glob('zh-cn_resources_index.md.*.js') if '.lean.' not in p.name]
        script,=code
        sizes.append(script.stat().st_size)
    log=(work/'suite.log').read_text('utf8')
    tests={k:int(n) for k,n in re.findall(r'^# (tests|pass|fail|cancelled|skipped) (\d+)$',log,re.M)}
    assert tests==dict(tests=716,**{'pass':716},fail=0,cancelled=0,skipped=0)
    result=dict(script=digest(Path(__file__)),browser=stage,development=digest(work/'dev-result.json'),
                search=search,changes=changed,other_main=len(groups[0])-1,resource_script_bytes=sizes,
                transport=transfer,tests=tests)
    write(Path(__file__).with_suffix('.json'),result)
    write(Path(lookup.__file__).with_suffix('.json'),dev)
    print(sizes,tests)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
