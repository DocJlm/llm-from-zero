"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='8c794d7cac8e843cc772acb3ea2c334aa6d7d517'
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
intro='zh-cn/resources/index'
part='zh-cn/course/13-inference-deployment/'
benchmark=part+'benchmark'
service=part+'model-service'
translation='zh-cn/labs/reservation-translation'


def examples():
    import re, subprocess, sys
    from zipfile import ZipFile
    from tempfile import TemporaryDirectory
    result={}
    cases=[
        ('docs/zh-cn/course/13-inference-deployment/benchmark.md','record-client-version','compare_client.py',
         ['inference-experiments/inference-experiments','inference-cpu-record/inference-cpu-record'],
         ['dfd38d34eb64 49a9eb354ff4 False','True']),
        ('docs/zh-cn/labs/reservation-translation.md','shared-questions','compare_inputs.py',
         ['156-reservation-translation/ptq-package-v1','156-reservation-translation/scorer-package-v2'],
         ['8 16','False','True'])
    ]
    for path,anchor,script,sources,expected in cases:
        article=(ROOT/path).read_text('utf8').split('{#'+anchor+'}',1)[1].split('\n### ',1)[0]
        code,=re.findall(r'(?:~~~|`{3})python\n(.*?)\n(?:~~~|`{3})',article,re.S)
        with TemporaryDirectory(prefix='reader-') as scratch:
            base=Path(scratch)
            for source in sources:
                with ZipFile(ROOT/'docs/public/labs'/(source+'.zip')) as z:
                    for name in z.namelist():
                        if anchor=='shared-questions':
                            if name!='inputs.jsonl':
                                continue
                            target=base/Path(source).name/name
                        else:
                            if name not in ('inference-experiments/labs/80-model-service/client.py',
                                            'inference-experiments/labs/81-inference-benchmark/cases.json',
                                            'inference-cpu-record/attempt/plan.json','inference-cpu-record/attempt/cases.json'):
                                continue
                            target=base/name
                        target.parent.mkdir(parents=True,exist_ok=True)
                        target.write_bytes(z.read(name))
            (base/script).write_text(code+'\n',encoding='utf8')
            lines=subprocess.check_output([sys.executable,'-I','-B','-S',script],cwd=base,timeout=10).decode().splitlines()
            assert lines==expected,lines
            result[script]=lines
        assert not base.exists()
    return result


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
    assert len(delta)==16 and len(changed)==91 and delta[-1][0]==PIN
    assert {'START_HERE.md','research/first-edition-review/axis-inputs-20261227.json',
            'docs/public/notices/experiment-packages.txt'}<=changed
    assert all(mode=='100644' and after!=proj.trial.ZERO
               for _,rows in delta for _,_,_,mode,after in rows)
    deny=proj.prev.source.needles(proj.prev.source.contact())
    previous=proj.PIN
    last={}
    reports=[]
    with TemporaryDirectory(dir=work,prefix='updates-') as tmp:
        copies,stats=proj.trial.delta(Path(tmp),delta,{},set())
        print(stats,flush=True)
        assert stats['objects']==stats['statuses']==105 and stats['new_handoffs']==5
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
    assert build['tests']==784 and build['publishing']==28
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
    html={k:(root/(k+'.html')).read_text('utf8') for k in (intro,benchmark,service,translation)}
    assert all('katex-error' not in s for s in html.values())
    prefix='https://docjlm.github.io/llm-from-zero/'
    targets={k:{urljoin(prefix+k,href) for href in lab.urls(text)} for k,text in html.items()}
    anchors={intro:'pack-contents',service:'stream-ending',benchmark:'record-client-version',
             translation:'shared-questions'}
    for key,anchor in anchors.items():
        assert html[key].count('id="'+anchor+'"')==1
    for left,right in [(intro,translation),(translation,intro),(intro,benchmark),(benchmark,service),
                       (service,benchmark)]:
        assert prefix+right.removesuffix('index')+'#'+anchors[right] in targets[left],(left,right)
    notice='notices/experiment-packages.txt'
    assert digest(root/notice)==digest(ROOT/'docs/public'/notice)
    sample=examples()
    result=dict(links=links,nav=nav,archives=len(files),manifest=build['manifest'],sample=sample,
                html={k:digest(root/(k+'.html')) for k in html})
    write(work/'package-graph.json',result)
    print(links,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'package-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 6
    write(work/'package-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    from tempfile import TemporaryDirectory
    source=read(HERE/'package-origins-20261227.json')['sources']
    terms={'indexpool-v1.zip':'不含 GLM 权重','inference-cpu-record.zip':'采集时的 client.py',
           'meta-step.zip':'一维回归','parallel-pairs.zip':'六张卡片',
           'preserve-edits-complete-cpu-v1.zip':'4,794 张 PNG',
           'turning-boat-complete-cpu-v1.zip':'18,748 张 PNG',
           'ptq-package-v1.zip':'不含 truth.jsonl','scorer-package-v2.zip':'7 条手写回答'}
    current=[dict(kind='current',hash=source[k]['sha256'],word=v) for k,v in terms.items()]
    checks=[
        dict(kind='retired',hash='93b3648a43d508620bdfe7fae33b9530a5ddb67624167e0567f103ec96aeef0c',word='现用的'),
        dict(kind='original',hash='44bd996b2ef9d13e42805b54cd447459ac81ba4bef043621d21bfdc227e84489',word='现用的'),
        dict(kind='member',hash='53cd6545e576318ca7e0323c2bb41b7c7ba95eb39da847a440c78c01dbc61421',word='内部说明见')
    ]
    with TemporaryDirectory(dir=work) as tmp:
        path=Path(tmp)
        changed=path/'scorer-package-v2.zip'
        sample=ROOT/'docs/public'/source[changed.name]['path']
        assert digest(sample)==current[-1]['hash']
        renamed=path/'renamed.zip'
        renamed.write_bytes(sample.read_bytes())
        changed.write_bytes(sample.read_bytes()+b'!')
        conf=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),
                  items=current,checks=checks,renamed=renamed.as_posix(),
                  altered=dict(file=changed.as_posix(),hash=digest(changed)))
        script=path/'package-browser.js'
        script.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(conf,ensure_ascii=False)),'utf8')
        with http.serve(work,site/'pages'):
            result=http.cli_run.exercise(str(cli),script)
    assert not path.exists()
    assert not result['errors'],result['errors'][:4]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    assert len(result['pictures'])==8
    for v in result['visits']:
        assert [r['id'] for r in v['visits']]==['pack-contents','shared-questions','pack-contents',
                                    'record-client-version','stream-ending','record-client-version']
        assert len(v['states'])==13 and not v['sent'],v
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'package-browser.json',result)
    print([(v['width'],len(v['states']),len(v['visits'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    updates=read(work/'updates.json')
    assert updates['author']==PIN and updates['temporaryRemoved']
    result['updates']=updates
    for key in ['graph','browser','search']:
        value=read(work/('package-'+key+'.json'))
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
