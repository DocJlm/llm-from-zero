"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='57a739dba00558024cad282c27e8851f6fa557b4'
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
UPSTREAM=ROOT/'research/manifests/gemini-choices-20261227.json'
GUIDE='models/gemini'
LAB='labs/gemini'
WHO='course/16-multimodal/speech-recognition'
STOP='course/16-multimodal/speech-generation-dialogue'


def versions(work):
    from tempfile import TemporaryDirectory
    proj=import_module('reader-arrows-20261227-project')
    receipt=HERE/'reader-arrows-20261227.json'
    last=read(receipt)
    assert last['build']['private']==proj.PIN and last['build']['driver']==digest(Path(proj.__file__))
    assert last['temporaryRemoved'] and last['source']=='2731740f08f86be3889c5cfbb28ca3e471c522a9'
    h=proj.history
    delta=h.transitions(proj.git(ROOT,*h.RAW[:-1],proj.PIN+'..'+PIN))
    paths={p for _,rows in delta for p,*_ in rows}
    assert len(delta)==2 and len(paths)==28 and delta[-1][0]==PIN
    assert all(mode=='100644' and after!=proj.trial.ZERO for _,rows in delta for _,_,_,mode,after in rows)
    previous=proj.PIN
    deny=proj.prev.source.needles(proj.prev.source.contact())
    ledger=[]
    with TemporaryDirectory(dir=work,prefix='checks-') as tmp:
        files,stats=proj.trial.delta(Path(tmp),delta,{},set())
        print(stats,flush=True)
        assert stats['objects']==stats['statuses']==28 and stats['new_handoffs']==1
        assert not stats['field_files'] and not stats['members'] and stats['mentions']==38
        for rev,rows in delta:
            assert proj.git(ROOT,'rev-parse',rev+'^').decode().strip()==previous
            previous=rev
            versions={}
            for p,_,before,_,after in rows:
                path=files[after]
                raw=path.read_bytes()
                assert not proj.prev.source.matched(raw,deny)
                assert (proj.trial.identify('blob',raw)!=after)==(p=='HANDOFF.md')
                versions[p]=digest(path)
            ledger.append(dict(revision=rev,files=versions))
    assert not Path(tmp).exists()
    write(work/'updates.json',dict(base=proj.PIN,private=PIN,reader=last['source'],prior=digest(receipt),
          stats=stats,paths=len(paths),versions=ledger,temporaryRemoved=True,projectedCommits=False))


def locate(work):
    site,=work.glob('pages-*')
    build=read(work/'build.json')
    assert build['source']==PIN and not build['uploaded']
    assert build['driver']==digest(Path(owner.__file__))
    assert build['manifest']==digest(site/'manifest.json') and build['heapMiB']==5760
    assert build['tests']==804 and build['publishing']==28
    return site, build


def graph(work):
    site,build=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    assert nav['from_first']==553 and nav['courses']==180 and nav['parts']==17
    files,refs=lab.archives(site)
    assert len(files)==len(refs)==200
    html={k:(root/'zh-cn'/(k+'.html')).read_text('utf8') for k in [GUIDE,LAB,WHO,STOP]}
    assert all('katex-error' not in (root/(k+'.html')).read_text('utf8') for k in names)
    assert html[GUIDE].count('data-graph-layers') == 1
    prefix='https://docjlm.github.io/llm-from-zero/zh-cn/'
    targets={k:{urljoin(prefix+k,href) for href in lab.urls(text)} for k,text in html.items()}
    for name,step,other in [(LAB,'graph-score-check','graphwalks-f1'),(WHO,'speaker-evidence','gemini-live-tasks'),
                            (STOP,'cancel-speech','gemini-live-tasks')]:
        assert prefix+name+'#'+step in targets[GUIDE] and prefix+GUIDE+'#'+other in targets[name]
        assert html[name].count('id="'+step+'"')==html[GUIDE].count('id="'+other+'"')==1
    source=read(UPSTREAM)['files']
    assert len(source)==10 and all(r['status']==200 for r in source)
    use=[r for r in source if not r['id'].endswith('-method') or 'helium' in r['id']]
    assert all(r['link'] in targets[GUIDE] or r['link'] in html[GUIDE] for r in use)
    assert '86.8%' in html[GUIDE] and '58.5%' in html[GUIDE] and '28.3 个百分点' in html[GUIDE]
    out=dict(manifest=build['manifest'],html={k:digest(root/'zh-cn'/(k+'.html')) for k in html},
             links=links,nav=nav,archives=len(files),sourceCheck=digest(UPSTREAM),
             experiment=digest(ROOT/'tests/graph-layers.test.mjs'))
    write(work/'gemini-graph.json',out)
    print(links,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'gemini-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 8
    write(work/'gemini-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix())
    path=work/'gemini-browser.js'
    path.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),path)
    assert not result['errors'],result['errors'][:4]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for v in result['visits']:
        assert [r['id'] for r in v['visits']]==[
            'graphwalks-f1','graph-score-check','graphwalks-f1','gemini-live-tasks','speaker-evidence',
            'gemini-live-tasks','cancel-speech','gemini-live-tasks']
        assert v['reset'] and len(v['states'])==7 and v['answer']
        assert len({tuple(a['scores']) for a in v['states']})==6
    assert len(result['pictures'])==8
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'gemini-browser.json',result)
    print([(v['width'],len(v['states']),len(v['visits'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    result['updates']=read(work/'updates.json')
    assert result['updates']['private']==PIN and result['updates']['temporaryRemoved']
    for key in ['graph','browser','search']:
        value=read(work/('gemini-'+key+'.json'))
        assert value['manifest']==build['manifest']
        result[key]=value
    for k,v in build['logs'].items():
        assert digest(work/(k+'.log'))==v['log']
    assert result['browser']['program']==digest(browser_js)
    assert result['search']['sections']['script']==digest(index_js)
    for pic in result['browser']['pictures']:
        assert digest(work/pic['file'])==pic['sha256']
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    args=[Path(p).resolve(strict=True) for p in sys.argv[2:]]
    {'graph':graph,'browser':browser,'search':search,'finish':finish,'versions':versions}[sys.argv[1]](*args)
