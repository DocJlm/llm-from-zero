"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
INITIAL='c9eb50e5c7e49177ec95d5ab4da181338077d94a'
PIN=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
baseline=PIN==INITIAL
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
UPSTREAM=HERE/'diffusion-pixels-20261227.json'
GUIDE='resources/index'
LAB='course/16-multimodal/latent-image-generation'
CIFAR='course/16-multimodal/image-diffusion'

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
        assert stats['objects']==stats['statuses']==sum(len(rows) for _,rows in delta) and stats['new_handoffs']==2
        assert not stats['field_files'] and not stats['members'] and stats['mentions']==76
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
    assert build['tests']==(811 if baseline else 813) and build['publishing']==28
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
    html={k:(root/'zh-cn'/(k+'.html')).read_text('utf8') for k in [GUIDE,LAB,CIFAR]}
    assert all('katex-error' not in (root/(k+'.html')).read_text('utf8') for k in names)
    for name,marker in ((LAB,'pixel-rounding'),(GUIDE,'preview-arrays'),(CIFAR,'which-state')):
        assert html[name].count('id="'+marker+'"')==1,(name,marker)
    assert '0.11259455' in html[LAB] and '0.11261401' in html[LAB]
    assert '采样四连图' in html[GUIDE] and '扩散末图' in html[GUIDE]
    assert all('#preview-arrays' in html[n] for n in (LAB,CIFAR))
    score=read(UPSTREAM)
    assert score['slots']['bothUniqueChanged']==14 and score['slots']['acceptanceChanged']==0
    assert score['slots']['slots']==3456
    import hashlib
    inventory=[]
    for d in ('cifar-chains','conditional-ddim'):
        name='labs/'+d+'/CREDITS.txt'
        assert digest(root/name)==digest(ROOT/'docs/public'/name)
        for path in (root/'labs'/d).glob('*.png'):
            inventory.append(path.relative_to(root).as_posix()+'\t'+digest(path)+'\n')
    assert len(inventory)==1046
    assert hashlib.sha256(''.join(sorted(inventory)).encode()).hexdigest()==score['inventory']
    assert all(item['sha256'] in [x[1] for x in refs.values()] for item in score['archives'])
    if not baseline:
        guides={'133-index-pool':'source-notes-v1.txt'}
        guides.update({x:'SOURCES-v1.txt' for x in ['141-av-layout','142-music-hierarchy','143-reference-voice']})
        guides.update({x:'SOURCES.md.txt' for x in ['150-faithful-cells','151-preserve-edits',
                                                '152-turning-boat','153-beat-preservation']})
        for scope,note in guides.items():
            rel=Path('labs')/scope/note
            assert digest(root/rel)==digest(ROOT/'docs/public'/rel)
        assert '查询时不会向网站索取对应的图片' in html[GUIDE]
    out=dict(manifest=build['manifest'],html={k:digest(root/'zh-cn'/(k+'.html')) for k in html},
             links=links,nav=nav,archives=len(files),sourceCheck=digest(UPSTREAM),
             test=digest(ROOT/'tests/diffusion-previews.test.mjs'),inventory=score['inventory'])
    write(work/'pixels-graph.json',out)
    print(links,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'pixels-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 8
    write(work/'pixels-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    images=site/'pages/labs/conditional-ddim'
    upload=images/'S-AE-101-n16-s1-r11-c2s0p1.png'
    pasted=images/'Z-PIX-c0s1p1.png'
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),
             upload=upload.as_posix(),pasted=digest(pasted),baseline=baseline)
    path=work/'pixels-browser.js'
    path.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),path)
    assert not result['errors'],result['errors'][:4]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for v in result['visits']:
        if baseline and v.get('unwantedViewer'):
            assert v['touch'] and v['modalAt'] in (512,513,515) and not v['controls']
        else:
            assert v['slots']==[514,512,513,515,643,2] and v['controls'] and not v.get('unwantedViewer')
        assert v['file'] and v['hash'] and v['final']
        if not baseline:
            assert not v['requests'] and v['offline']
    assert len(result['pictures'])==8
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'pixels-browser.json',result)
    print([(v['width'],len(v['slots']),len(v['requests'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False,baseline=baseline)
    result['updates']=read(work/'updates.json')
    assert result['updates']['private']==PIN and result['updates']['temporaryRemoved']
    for key in ['graph','browser','search']:
        value=read(work/('pixels-'+key+'.json'))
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
