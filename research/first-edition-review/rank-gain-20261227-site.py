"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='42070d9d5b90d336ac6112a94d64341cc571fa00'
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
ROOTNOTE=ROOT/'research/reading/rank-gain-20261227'
TRIAL=ROOTNOTE.with_suffix('.json')
LESSON='course/15-applications/retrieval-answer-evaluation'
LEX='course/15-applications/lexical-retrieval'
LAB='labs/code-file-retrieval'
PAPER='papers/bge-m3'


def versions(work):
    from tempfile import TemporaryDirectory
    proj=import_module('edition-sync-20261227-project')
    receipt=HERE/'edition-sync-20261227.json'
    last=read(receipt)
    assert last['build']['private']==proj.PIN and last['build']['driver']==digest(Path(proj.__file__))
    assert last['temporaryRemoved'] and last['source']=='fc5651e4076b3900a44e37e843fddb735e5e1baf'
    h=proj.history
    delta=h.transitions(proj.git(ROOT,*h.RAW[:-1],proj.PIN+'..'+PIN))
    paths={p for _,rows in delta for p,*_ in rows}
    assert len(delta)==5 and len(paths)==51 and delta[-1][0]==PIN
    assert all(mode=='100644' and after!=proj.trial.ZERO for _,rows in delta for _,_,_,mode,after in rows)
    previous=proj.PIN
    deny=proj.prev.source.needles(proj.prev.source.contact())
    ledger=[]
    with TemporaryDirectory(dir=work,prefix='checks-') as tmp:
        files,stats=proj.trial.delta(Path(tmp),delta,{},set())
        print(stats,flush=True)
        assert stats['objects']==stats['statuses']==57 and stats['new_handoffs']==3
        assert not stats['field_files'] and not stats['members'] and stats['mentions']==114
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
    assert build['tests']==795 and build['publishing']==28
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
    html={k:(root/'zh-cn'/(k+'.html')).read_text('utf8') for k in [LESSON,LEX,LAB,PAPER]}
    assert all('katex-error' not in (root/(k+'.html')).read_text('utf8') for k in names)
    assert html[LESSON].count('aria-label="同样四份资料，两张榜单"')==1
    prefix='https://docjlm.github.io/llm-from-zero/zh-cn/'
    targets={k:{urljoin(prefix+k,href) for href in lab.urls(text)} for k,text in html.items()}
    for a,b,m in [(PAPER,LESSON,'same-three'),(LESSON,PAPER,'query-weights'),(LESSON,LAB,'binary-gain'),
                  (LAB,LESSON,'same-three')]:
        assert html[b].count('id="'+m+'"')==1
        assert prefix+b+'#'+m in targets[a],(a,b,m)
    urls=read(ROOTNOTE.with_name(ROOTNOTE.name+'-links.json'))['rows']
    for i,k in enumerate([LEX,LEX,LEX,LESSON],1):
        assert urls[i]['status']==200 and urls[i]['url'] in targets[k]
    trial=read(TRIAL)
    assert trial['program']==digest(TRIAL.with_suffix('.py')) and sum(x['compared'] for x in trial['checks'])==325
    for bundle in trial['bundles']:
        assert bundle['sha256'] in [val[1] for val in refs.values()]
    script=(ROOT/'docs/zh-cn'/(LESSON+'.md')).read_text('utf8').split('{#same-three}',1)[1]
    example=script.split('```python\n',1)[1].split('\n```',1)[0]
    proc=subprocess.run([sys.executable,'-B','-X','utf8','-c',example],cwd=work,capture_output=True,check=True)
    lines=proc.stdout.decode().splitlines()
    assert not proc.stderr and lines==[' '.join(str(round(trial['scores'][s]['3'][mode],6)) for s in ['CDAB','DACB'])
                        for mode in ['linear','exp2_minus_one']]
    out=dict(manifest=build['manifest'],html={k:digest(root/'zh-cn'/(k+'.html')) for k in html},
             links=links,nav=nav,archives=len(files),experiment=digest(TRIAL),worked=lines,chapterLinks=4)
    write(work/'gain-graph.json',out)
    print(links,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'gain-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 10
    assert [r['query'] for r in sections['rows'] if r['rank']!=1]==sections['originalMisses']==['每种语言等权']
    assert sections['rows'][4]['originalFirstGoalMet'] is False
    write(work/'gain-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    trial=read(TRIAL)
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),
             reference=[trial['scores'][k] for k in ['CDAB','DACB']])
    path=work/'gain-browser.js'
    path.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),path)
    assert not result['errors'],result['errors'][:4]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for v in result['visits']:
        assert [r['id'] for r in v['visits']]==['same-three','binary-gain','same-three','query-weights','same-three']
        assert len(v['answers'])==4 and v['reset']
        assert len({(r['mode'],r['depth']) for r in v['states']})==len(v['states'])==12
    assert len(result['pictures'])==8
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'gain-browser.json',result)
    print([(v['width'],len(v['states']),len(v['visits'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    result['updates']=read(work/'updates.json')
    assert result['updates']['private']==PIN and result['updates']['temporaryRemoved']
    for key in ['graph','browser','search']:
        value=read(work/('gain-'+key+'.json'))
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
