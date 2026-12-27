"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='7ea56f6fd49b26f72dc74efd662902406af691a1'
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
TRIAL=HERE/'tensor-files-20261227.json'
GUIDE='resources/index'
CHECK='labs/unified-multimodal'
COPY='labs/capability-project'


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
    assert len(delta)==7 and len(paths)==74 and delta[-1][0]==PIN
    assert all(mode=='100644' and after!=proj.trial.ZERO for _,rows in delta for _,_,_,mode,after in rows)
    previous=proj.PIN
    deny=proj.prev.source.needles(proj.prev.source.contact())
    ledger=[]
    with TemporaryDirectory(dir=work,prefix='checks-') as tmp:
        files,stats=proj.trial.delta(Path(tmp),delta,{},set())
        print(stats,flush=True)
        assert stats['objects']==stats['statuses']==83 and stats['new_handoffs']==4
        assert not stats['field_files'] and not stats['members'] and stats['mentions']==152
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
    assert build['tests']==798 and build['publishing']==28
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
    html={k:(root/'zh-cn'/(k+'.html')).read_text('utf8') for k in [GUIDE,CHECK,COPY]}
    assert all('katex-error' not in (root/(k+'.html')).read_text('utf8') for k in names)
    assert html[GUIDE].count('aria-label="核对下载文件"')==1
    assert '检查点包' in html[GUIDE] and '324093' in html[COPY] and 'step-001800.pt' in html[CHECK]
    prefix='https://docjlm.github.io/llm-from-zero/zh-cn/'
    targets={k:{urljoin(prefix+k,href) for href in lab.urls(text)} for k,text in html.items()}
    for a,b,m in [(GUIDE, CHECK, 'ten-validation-steps'), (GUIDE, COPY, 'missing-marker'),
                  (COPY, GUIDE, 'count-files'), (CHECK, GUIDE, 'check-lab-zip')]:
        assert html[b].count('id="'+m+'"')==1
        assert prefix+(b if b!=GUIDE else 'resources/')+'#'+m in targets[a],(a,b,m)
    trial=read(TRIAL)
    index=ROOT/'docs/.vitepress/tensor-files.json'
    inventory=read(index)
    assert inventory['listSHA256']==digest(root/'labs/archive-checksums.txt')
    assert len(inventory['packages'])==trial['inventory']['matched']==36
    hashes={v[1] for v in refs.values()}
    assert all(v['hash'] in hashes for v in inventory['packages'].values())
    assert trial['fixture']['zipSHA256'] in hashes
    assert sum(sum(v['formats'].values()) for v in inventory['packages'].values())==3247
    out=dict(manifest=build['manifest'],html={k:digest(root/'zh-cn'/(k+'.html')) for k in html},
             links=links,nav=nav,archives=len(files),experiment=digest(TRIAL),index=digest(index),labLinks=4)
    write(work/'tensor-graph.json',out)
    print(links,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'tensor-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 8
    write(work/'tensor-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    site_path=site/'pages/labs/archive-checksums.txt'
    values={Path(r).name:k for k,r in [s.split('  ',1) for s in site_path.read_text('utf8').splitlines()]}
    selected=['checkpoint-selection.zip','capability-project-v2.zip','assistant-workbook.zip',
              'two-counter-source-v2.zip','parallel-pairs.zip']
    previous,=[s.split()[-1] for s in (site/'pages/notices/reader-versions.txt').read_text('utf8')
               .split(values[selected[1]],1)[1].splitlines()[1:2]]
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),
             reference=[values[p] for p in selected]+[previous])
    path=work/'tensor-browser.js'
    path.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),path)
    assert not result['errors'],result['errors'][:4]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for v in result['visits']:
        assert [r['id'] for r in v['visits']]==['check-lab-zip','count-files','missing-marker',
                                                  'count-files','ten-validation-steps','check-lab-zip']
        assert v['reset'] and len(v['states'])==9
    assert len(result['pictures'])==8
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'tensor-browser.json',result)
    print([(v['width'],len(v['states']),len(v['visits'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    result['updates']=read(work/'updates.json')
    assert result['updates']['private']==PIN and result['updates']['temporaryRemoved']
    for key in ['graph','browser','search']:
        value=read(work/('tensor-'+key+'.json'))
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
