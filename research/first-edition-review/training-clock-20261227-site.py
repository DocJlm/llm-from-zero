"""Use the one temporary Pages build. Recheck exercises, links, search and the reader's actions."""
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='a17fe63854e40ed24280515bfecc008e480a5bd1'
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')
exercise=import_module('training-clock-20261227')
browser_js=HERE/(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
intro='zh-cn/resources/memory-ledger'
part='zh-cn/course/12-training-systems/'
rate=part+'training-profiling'
plan=part+'training-plan-and-recovery'


def locate(work):
    site,=work.glob('pages-*')
    build=read(work/'build.json')
    assert build['source']==PIN and not build['uploaded']
    assert build['driver']==digest(Path(owner.__file__))
    assert build['manifest']==digest(site/'manifest.json') and build['heapMiB']==5760
    assert build['tests']==783 and build['publishing']==28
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
    html={k:(root/(k+'.html')).read_text('utf8') for k in (intro,rate,plan)}
    assert all('katex-error' not in s for s in html.values())
    prefix='https://docjlm.github.io/llm-from-zero/'
    targets={k:{urljoin(prefix+k,href) for href in lab.urls(text)} for k,text in html.items()}
    for key,anchor in ((rate,'count-whole-update'),(plan,'device-seconds')):
        assert html[key].count('id="'+anchor+'"')==1
        assert prefix+key+'#'+anchor in targets[intro]
    assert prefix+rate+'#count-whole-update' in targets[plan]
    sample=exercise.verify()
    assert sample==read(HERE/'training-clock-20261227.json')
    result=dict(links=links,nav=nav,archives=len(files),manifest=build['manifest'],sample=sample,
                html={k:digest(root/(k+'.html')) for k in html})
    write(work/'clock-graph.json',result)
    print(links,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'clock-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 6
    write(work/'clock-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))



def browser(work,cli):
    site,build=locate(work)
    conf=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix())
    script=work/'clock-browser.js'
    script.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(conf)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:4]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    assert len(result['pictures'])==12
    for v in result['visits']:
        assert [r['id'] for r in v['visits']]==['count-whole-update','updates-and-targets',
                                             'device-seconds','count-whole-update']
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(browser_js))
    write(work/'clock-browser.json',result)
    print(result['visits'],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    for key in ['graph','browser','search']:
        value=read(work/('clock-'+key+'.json'))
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
    {'graph':graph,'browser':browser,'search':search,'finish':finish}[sys.argv[1]](*args)
