"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
INITIAL='acaf644ff4881656742969a9199bcdd0cc838836'
PIN=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
FINAL='5a082cdbc435b0ec947080aad5f13f9d28c1cf0c'
assert PIN in (INITIAL,FINAL)
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
LAB='labs/index-pool'
DATA=ROOT/'docs/.vitepress/theme/data/indexpool-positions.json'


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
    assert len(delta)>0 and delta[-1][0]==PIN and INITIAL in [c for c,_ in delta]
    assert all(mode=='100644' and after!=proj.trial.ZERO for _,rows in delta for _,_,_,mode,after in rows)
    previous=proj.PIN
    deny=proj.prev.source.needles(proj.prev.source.contact())
    ledger=[]
    with TemporaryDirectory(dir=work,prefix='checks-') as tmp:
        files,stats=proj.trial.delta(Path(tmp),delta,{},set())
        print(stats,flush=True)
        by_path={}
        for _,group in delta:
            for p,_,_,_,oid in group:
                by_path.setdefault(oid,set()).add(p)
        pairs=[p for p in by_path.values() if len(p)>1]
        assert pairs==[{'docs/public/labs/133-index-pool/gate-results.svg','labs/133-index-pool/figures/gate-results.svg'}]
        assert stats['objects']==len(by_path) and stats['statuses']==sum(len(rows) for _,rows in delta)
        assert stats['new_handoffs']==4
        from io import BytesIO
        from zipfile import ZipFile
        with ZipFile(ROOT/'docs/public/labs/133-index-pool/indexpool-v1.zip') as package:
            sizes=[]
            for k in package.namelist():
                if k.endswith('.pt'):
                    with ZipFile(BytesIO(package.read(k))) as nested:
                        sizes.append(len(nested.infolist()))
            assert len(package.infolist())==28 and sorted(sizes)==[8]*3+[11]+[16]*6
        assert not stats['field_files'] and stats['members']==28+sum(sizes) and stats['mentions']==152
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
    assert build['tests']==(820 if PIN==INITIAL else 821) and build['publishing']==28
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
    from tempfile import TemporaryDirectory
    from zipfile import ZipFile
    chart=import_module('plot-labels-20261227')
    source=read(chart.SELF.with_suffix('.json'))
    for name, info in source['plots'].items():
        assert digest(root/name)==info['output']
    assert sum(x['labels'] for x in source['plots'].values())==536
    pages={p:root/'zh-cn'/(p+'.html') for p in [LAB, 'resources/index']}
    checks={p:f.read_text('utf8') for p,f in pages.items()}
    for page,anchor in [(LAB,'same-recall'),('resources/index','plot-labels')]:
        assert checks[page].count('id="'+anchor+'"')==1
        assert all('#'+anchor in doc for doc in checks.values())
    assert all('katex-error' not in (root/(n+'.html')).read_text('utf8') for n in names)
    assert all(s in checks[LAB] for s in ('1020', '0.3984375','逐次核对找回的位置','gate-results.svg'))
    assert '分组检索图' in checks['resources/index'] and '训练损失图' in checks['resources/index']
    entry,=[r for r in read(site/'manifest.json')['release'] if r['path']==chart.PACKAGE]
    bundle=site/'release'/entry['name']
    assert entry['url'] in checks[LAB] and not (root/chart.PACKAGE).exists()
    evidence=read(DATA)
    assert digest(bundle)==entry['sha256']==source['archive']['current']==evidence['archive']
    assert bundle.stat().st_size==entry['bytes']==source['archive']['bytes']
    with ZipFile(bundle) as pack:
        assert pack.read('lab133/'+chart.GATE)==(root/(chart.LAB+'gate-results.svg')).read_bytes()
        assert pack.read('lab133/training-run-v1/summary.json')==(root/(chart.LAB+'training-summary-v1.json')).read_bytes()
    script=root/'labs/indexpool-positions.py.txt'
    assert script.name in checks[LAB]
    assert digest(script)==digest(ROOT/'docs/public/labs'/script.name)
    with TemporaryDirectory(dir=work) as tmp:
        copy=Path(tmp)/'indexpool-positions.py'
        copy.write_bytes(script.read_bytes())
        cmd=[sys.executable,'-B','-X','utf8',copy,bundle]
        raw=subprocess.check_output(cmd+['--json'],cwd=tmp)
        assert json.loads(raw)==evidence and raw.replace(b'\r\n',b'\n')==DATA.read_bytes()
        stdout=subprocess.check_output(cmd,cwd=tmp).decode('utf8').splitlines()
        assert stdout[1:5]==['uniform 1020 / 2560 = 0.3984375','133 1020 / 2560 = 0.3984375',
                             '134 1015 / 2560 = 0.396484375','135 1020 / 2560 = 0.3984375']
        bad=Path(tmp)/'different.zip'
        bad.write_bytes(bundle.read_bytes()[:-1])
        negative=subprocess.run(cmd[:-1]+[bad],cwd=tmp,capture_output=True)
        assert negative.returncode and '先核对下载摘要' in negative.stderr.decode('utf8')
    assert not Path(tmp).exists()
    write(work/'positions-graph.json',dict(manifest=build['manifest'],pages={p:digest(f) for p,f in pages.items()},
          links=links,nav=nav,archives=len(files),plots=digest(chart.SELF.with_suffix('.json')),chartCount=len(source['plots']),
          archive=digest(bundle),script=digest(script),data=digest(DATA),lines=stdout,
          truncatedRejected=True,extractedRemoved=True,test=digest(ROOT/'tests/indexpool-positions.test.mjs')))
    print(links,stdout[:5],flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'positions-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 8
    write(work/'positions-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),slug=LAB,
             evidence=read(DATA),recheck=PIN==FINAL)
    path=work/'positions-browser.js'
    path.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),path)
    print([(v['width'],v['requests'][:6]) for v in result['visits']],flush=True)
    if PIN==INITIAL:
        # Record the observed prefetch regression. This run cannot pass the offline gate.
        failures=[failure for item in result['visits'] for failure in item.get('failed',[])]
        assert 1 <= len(failures) <= 2
        assert result['errors']==['Failed to load resource: net::ERR_INTERNET_DISCONNECTED']*len(failures)
        for item in result['visits']:
            if item['width']<500:
                assert not item['requests'] and not item.get('failed')
            elif item.get('failed'):
                problem,=item['failed']
                name=problem['resource']
                assert problem['phase']=='resources' and name.startswith('zh-cn_labs_answer-windows.md.')
                assert problem['reason']=='net::ERR_INTERNET_DISCONNECTED'
                # The initial request event can precede the offline switch.
                assert item['requests'] in ([],[['GET','other',name]])
                assert item['auto']==[name]
                print('Observed offline prefetch',item['width'],problem,flush=True)
            else:
                assert not item['requests']
    else:
        assert not result['errors'] and all(not item['requests'] and not item.get('failed') for item in result['visits'])
        assert all(item['afterClick'] and not item['auto'] for item in result['visits'])
    result['offlinePassed']=not result['errors'] and all(not row['requests'] for row in result['visits'])
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for v in result['visits']:
        assert len(v['states'])==7 and v['offline'] and v['anchor'] and v['samples']==2
        assert max(r['spill'] for r in v['states'])<=1
    assert len(result['pictures'])==8
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'positions-browser.json',result)
    print([(v['width'],len(v['states']),len(v['requests'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    result['updates']=read(work/'updates.json')
    assert result['updates']['private']==PIN and result['updates']['temporaryRemoved']
    for key in ['graph','browser','search']:
        value=read(work/('positions-'+key+'.json'))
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
