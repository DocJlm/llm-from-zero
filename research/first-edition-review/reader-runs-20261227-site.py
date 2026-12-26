"""Local site QA. Run graph, search and browser, then finish on the same temporary-pages.py folder."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='f4b246ed62feb65da5145b138fda688932eb5499'
lab=import_module('lab-directory-20261226')
survey=import_module('reader-link-review')
qa=lab.qa
http=qa.page_check.http
targets={'course/16-multimodal/image-diffusion':'which-state','labs/star-surface':'same-score'}
lesson=HERE/'part16-c-native/lesson.json'
atlas=ROOT/'docs/.vitepress/theme/data/cifar-observations.json'


def locate(work):
    site,=work.glob('pages-*')
    record=read(work/'build.json')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(HERE/'temporary-pages.py')
    assert record['manifest']==digest(site/'manifest.json')
    assert record['tests']==765 and record['publishing']==22
    return site,record


def graph(work):
    site,record=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    items={p['id']:p for p in lab.catalog}
    assert len(items)==560 and nav['from_first']==553
    panels=survey.panels(root,items)
    for page,mark in targets.items():
        article=(root/'zh-cn'/(page+'.html')).read_text('utf8')
        assert article.count('id="'+mark+'"')==1 and 'katex-error' not in article
    central,refs=lab.archives(site)
    assert len(central)==len(refs)==200
    preserved=read(HERE/'reader-runs-20261227-examples.json')['entries']
    cifar,star=[item['record'] for item in preserved]
    release,=[e for e in read(site/'manifest.json')['release'] if e['path']==star['zip']]
    entry='/llm-from-zero/'+cifar['zip']
    assert refs[entry]==(root/cifar['zip'],cifar['sha256'])
    assert refs[release['url']]==(site/'release'/release['name'],star['sha256'])
    for page,link in zip(targets,[entry,release['url']]):
        assert 'href="'+link+'"' in (root/'zh-cn'/(page+'.html')).read_text('utf8')
    assert digest(lesson)==cifar['evidence']['lesson'] and digest(atlas)==cifar['evidence']['arrayPrefixes']
    files=[frame['file'] for group in read(lesson)['routes'].values() for row in group for frame in row['frames'].values()]
    for file in files:
        key='labs/cifar-chains/'+file
        assert digest(root/key)==digest(ROOT/'docs/public'/key)
    assert len(files)==156
    result=dict(manifest=record['manifest'],links=links,nav=nav,panels=panels,
                archives=len(refs),targets=targets,frames=len(files),atlas=digest(atlas))
    print(links,len(refs),len(files),flush=True)
    write(work/'graph.json',result)


def search(work):
    _,record=locate(work)
    for script in ('tool-queues-20261226-titles.mjs','tool-queues-20261226.mjs','lab-directory-20261226.mjs',SELF.with_suffix('.mjs').name):
        subprocess.run(['node',HERE/script,work],cwd=ROOT,check=True)
    titles,rebuilt,queries,sections=[read(work/(k+'.json')) for k in ('catalog-title-check','rebuilt-search','checked-queries','sections')]
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert titles['entry']==rebuilt['entry']==queries['info']['index']==sections['index']
    assert queries['first']==queries['targets']==92 and len(queries['empty'])==3
    assert all(v['manifest']==record['manifest'] for v in (titles,rebuilt,queries['info'],sections))
    assert not queries['changed'],queries['changed']
    assert len(sections['rows'])==2 and sections['script']==digest(SELF.with_suffix('.mjs'))
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,
                                  queries=queries,sections=sections))


def browser(work,cli):
    site,record=locate(work)
    program=SELF.with_suffix('.js')
    params=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=work.as_posix(),
                targets=targets,atlas=read(atlas),lesson=read(lesson))
    js=work/'read.js'
    js.write_text(program.read_text('utf8').replace('__CFG__',json.dumps(params)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),js)
    assert not result['errors'],result['errors'][:3]
    assert [row['width'] for row in result['visits']]==[320,390,768,1280]
    assert all(row['frames']==156 and row['states']==52 for row in result['visits'])
    assert len(result['pictures'])==8
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    print(result['visits'],flush=True)
    write(work/'browser.json',dict(**result,program=digest(program),manifest=record['manifest']))


def finish(work):
    _,record=locate(work)
    result=dict(build=record,program=digest(SELF),uploaded=False)
    for name in ('graph','search','browser'):
        row=read(work/(name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    for name,row in record['logs'].items():
        assert digest(work/(name+'.log'))==row['log']
    assert result['browser']['program']==digest(SELF.with_suffix('.js'))
    assert result['search']['sections']['script']==digest(SELF.with_suffix('.mjs'))
    for pic in result['browser']['pictures']:
        assert digest(work/pic['file'])==pic['sha256']
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in sys.argv[2:]]
    {'browser':browser,'graph':graph,'search':search,'finish':finish}[sys.argv[1]](*paths)
