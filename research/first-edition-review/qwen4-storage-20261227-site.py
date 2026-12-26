"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='eee546c6b67d79cc9a8d849ad38e03b8a59bba0a'
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
model='zh-cn/models/qwen-hybrid-state'
guide='zh-cn/resources/memory-ledger'
exercise='zh-cn/labs/qwen3'
paper='zh-cn/papers/qwen3'
course='zh-cn/course/05-text-language/tokenizers-and-bpe'
raw=ROOT/'research/reading/qwen4-shards-20261227.json'
pieces=ROOT/'research/reading/qwen4-pieces-20261227.json'


def examples():
    from tempfile import TemporaryDirectory
    page=(ROOT/'docs'/(exercise+'.md')).read_text('utf8')
    script=page.split('{#qwen4-scales}')[1].split('```python\n',1)[1].split('\n```',1)[0]
    info=read(raw)['profiles']['fp8']
    assert script.count('+ 1 * 2')==1
    expect=[info['total'],read(pieces)['arithmetic']['fp8AboveHalf'],info['stored']]
    checks=[]
    with TemporaryDirectory() as folder:
        f=Path(folder)/'storage_check.py'
        for i,source in enumerate([script,script.replace('+ 1 * 2','+ 0 * 2')]):
            f.write_text(source,encoding='utf8')
            out=subprocess.check_output([sys.executable,'-B','-S',f.name],cwd=folder,timeout=15).split()
            assert list(map(int,out))==[v-i*2 for v in expect]
            checks.append(list(map(int,out)))
    assert not Path(folder).exists()
    return dict(python=sys.version.split()[0],results=checks)


def versions(work):
    from tempfile import TemporaryDirectory
    proj=import_module('unified-20261227-project')
    old=HERE/'unified-20261227.json'
    prior=read(old)
    assert prior['increment']['private']==proj.PIN
    assert prior['source']==prior['increment']['source']=='89c67a5af76aa50e7b2e1c91e2501e607f350b2c'
    h=proj.history
    delta=h.transitions(proj.git(ROOT,*h.RAW[:-1],proj.PIN+'..'+PIN))
    changed={p for _,rows in delta for p,*_ in rows}
    assert len(delta)==19 and len(changed)==112 and delta[-1][0]==PIN
    assert {'START_HERE.md','research/first-edition-review/axis-inputs-20261227.json',
            'docs/public/notices/experiment-packages.txt','research/reading/qwen4-shards-20261227.json',
            'research/reading/qwen4-pieces-20261227.json'}<=changed
    assert all(mode=='100644' and after!=proj.trial.ZERO
               for _,rows in delta for _,_,_,mode,after in rows)
    deny=proj.prev.source.needles(proj.prev.source.contact())
    previous=proj.PIN
    last={}
    reports=[]
    with TemporaryDirectory(dir=work,prefix='updates-') as tmp:
        copies,stats=proj.trial.delta(Path(tmp),delta,{},set())
        print(stats,flush=True)
        assert stats['objects']==stats['statuses']==131 and stats['new_handoffs']==6
        assert not stats['field_files'] and not stats['members']
        assert not any(proj.prev.source.matched(path.read_bytes(),deny) for path in copies.values())
        for rev,rows in delta:
            assert proj.git(ROOT,'rev-parse',rev+'^').decode().strip()==previous
            previous=rev
            selected={}
            for p,_,before,_,after in rows:
                assert p not in last or before==last[p]
                last[p]=after
                data=copies[after]
                assert (proj.trial.identify('blob',data.read_bytes())!=after)==(p=='HANDOFF.md')
                selected[p]=digest(data)
            reports.append(dict(author=rev,files=selected))
    assert not Path(tmp).exists()
    write(work/'updates.json',dict(author=PIN,base=proj.PIN,reader=prior['source'],priorReceipt=digest(old),
          stats=stats,paths=len(changed),versions=reports,temporaryRemoved=True,projectedCommits=False))


def locate(work):
    site,=work.glob('pages-*')
    build=read(work/'build.json')
    assert build['source']==PIN and not build['uploaded']
    assert build['driver']==digest(Path(owner.__file__))
    assert build['manifest']==digest(site/'manifest.json') and build['heapMiB']==5760
    assert build['tests']==787 and build['publishing']==28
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
    html={k:(root/(k+'.html')).read_text('utf8') for k in (model,guide,exercise,paper,course)}
    assert all('katex-error' not in s for s in html.values())
    prefix='https://docjlm.github.io/llm-from-zero/'
    targets={k:{urljoin(prefix+k,href) for href in lab.urls(text)} for k,text in html.items()}
    for left,right,anchor in [(guide,model,'same-label'),(model,guide,'qwen-storage'),
                  (exercise,model,'same-label'),(model,exercise,'qwen4-scales'),
                  (paper,exercise,'qwen4-pieces'),(course,exercise,'qwen4-pieces'),
                  (exercise,course,'qwen4-segments')]:
        assert html[right].count('id="'+anchor+'"')==1
        assert prefix+right+'#'+anchor in targets[left],(left,right)
    assert html[model].count('id="mtp-files"')==html[model].count('id="table-parts"')==1
    sample=examples()
    result=dict(links=links,nav=nav,archives=len(files),manifest=build['manifest'],sample=sample,
                html={k:digest(root/(k+'.html')) for k in html})
    write(work/'qwen-graph.json',result)
    print(links,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'qwen-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 8
    write(work/'qwen-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    db=read(raw)['profiles']
    rows=[]
    for key in ('v35','v4','fp8'):
        x=db[key]
        rows.append(dict(key=key,table=x['byGroup'].get('ngram',0),all=x['total'],header=x['prefix'],bytes=x['stored']))
    conf=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),reference=rows)
    script=work/'qwen-browser.js'
    script.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(conf)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:5]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    assert len(result['pictures'])==8
    for v in result['visits']:
        assert [r['id'] for r in v['visits']]==['same-label','qwen4-scales','same-label',
                                     'qwen4-segments','qwen4-pieces','qwen4-segments']
        assert len(v['states'])==6 and len({(r['unit'],r['mode']) for r in v['states']})==6
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'qwen-browser.json',result)
    print([(v['width'],len(v['states']),len(v['visits'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    updates=read(work/'updates.json')
    assert updates['author']==PIN and updates['temporaryRemoved']
    result['updates']=updates
    for key in ['graph','browser','search']:
        value=read(work/('qwen-'+key+'.json'))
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
