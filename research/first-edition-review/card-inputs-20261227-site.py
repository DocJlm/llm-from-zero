"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
INITIAL='92f7644deb8a5702c85e1fbade9d9b4cbac8bf44'
PIN=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert PIN==INITIAL
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
LAB='course/15-applications/limited-tools'
DATA=ROOT/'docs/.vitepress/theme/data/card-inputs.json'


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
        assert stats['objects']==stats['statuses']==sum(len(rows) for _,rows in delta) and stats['new_handoffs']==3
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
    assert build['tests']==816 and build['publishing']==28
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
    page=root/'zh-cn'/(LAB+'.html')
    html=page.read_text('utf8')
    assert all('katex-error' not in (root/(k+'.html')).read_text('utf8') for k in names)
    for anchor in ('card-inputs','replay-card-inputs'):
        assert html.count('id="'+anchor+'"')==1
        assert '#'+anchor in html
    assert all(s in html for s in ('固定两项','只传卡号','只传版本','传入两项','try_cards.py'))
    import zipfile
    import hashlib
    from tempfile import TemporaryDirectory
    labpath='labs/86-limited-tools/'
    logical='labs/application-retrieval/application-retrieval.zip'
    item,=[r for r in read(site/'manifest.json')['release'] if r['path']==logical]
    assert item['name']=='application-retrieval.zip' and item['url'] in html
    bundle=site/'release'/item['name']
    assert not (root/logical).exists()
    assert digest(bundle)==item['sha256']==digest(ROOT/'docs/public'/logical)
    assert bundle.stat().st_size==item['bytes']
    source=ROOT/'docs/zh-cn'/(LAB+'.md')
    code=source.read_text('utf8').split('#### 单步练习')[1].split('```python\n')[1].split('```')[0]
    data=read(DATA)
    subprocess.run([sys.executable,'-B',HERE/'card-inputs-20261227.py'],check=True)
    with TemporaryDirectory(dir=work) as tmp, zipfile.ZipFile(bundle) as z:
        path=Path(tmp)
        checked={}
        for name in ('replay.py','cards.json','parameters.json','answer.schema.json','task.json','fixtures.jsonl','requirements.txt'):
            raw=z.read('application-retrieval/'+labpath+name)
            assert raw==(ROOT/labpath/name).read_bytes()
            checked[name]=hashlib.sha256(raw).hexdigest()
            (path/name).write_bytes(raw)
        assert checked['replay.py']==data['runner_sha256']
        (path/'try_cards.py').write_text(code,encoding='utf8')
        cmd=[sys.executable,'-B','-X','utf8']
        lines=subprocess.check_output(cmd+['try_cards.py'],cwd=path).decode().splitlines()
        assert lines==['{card_id} {version} {code} {calls}'.format(**r) for r in data['rows']]
        probe=code.replace('print(card, version, event["code"], result["counts"]["tool_body_calls"])',
                           'print(event["raw"]["sha256"])')
        hashes=subprocess.check_output(cmd+['-c',probe],cwd=path).decode().splitlines()
        assert hashes==[r['proposal_sha256'] for r in data['rows']]
    assert not path.exists()
    write(work/'cards-graph.json',dict(manifest=build['manifest'],html=digest(page),
          links=links,nav=nav,archives=len(files),bundle=digest(bundle),checked=checked,
          code=hashlib.sha256(code.encode()).hexdigest(),outputs=lines,hashes=hashes,
          results=digest(DATA),test=digest(ROOT/'tests/card-inputs.test.mjs'),temporaryRemoved=True))
    print(links,lines,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'cards-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 8
    write(work/'cards-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),slug=LAB)
    path=work/'cards-browser.js'
    path.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),path)
    assert not result['errors'],result['errors'][:4]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for v in result['visits']:
        assert len(v['states'])==5 and v['offline'] and not v['requests'] and v['anchor']
        assert max(r['spill'] for r in v['states'])<=1
    assert len(result['pictures'])==4
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'cards-browser.json',result)
    print([(v['width'],len(v['states']),len(v['requests'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    result['updates']=read(work/'updates.json')
    assert result['updates']['private']==PIN and result['updates']['temporaryRemoved']
    for key in ['graph','browser','search']:
        value=read(work/('cards-'+key+'.json'))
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
