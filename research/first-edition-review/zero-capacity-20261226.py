"""Run graph/search/browser/finish against a single temporary-pages.py build, in that order."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN="344320cda3b16d94b2e1564f993a9bd91715c6ab"
lab=import_module('lab-directory-20261226')
survey=import_module('reader-link-review')
qa=lab.qa
http=qa.page_check.http
lesson='course/12-training-systems/sharded-training-state'
guide='resources/memory-ledger'
anchors=['zero-capacity','先动手改几个条件','zero-buffers']


def locate(work):
    site,=work.glob('pages-*')
    record=read(work/'build.json')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(HERE/'temporary-pages.py')
    assert record['manifest']==digest(site/'manifest.json')
    assert record['tests']==758 and record['publishing']==22
    return site,record


def graph(work):
    site,record=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    items={p['id']:p for p in lab.catalog}
    assert len(items)==560
    panels=survey.panels(root,items)
    scope=qa.prior.scope
    pages={key:r for key,r in items.items() if r['kind']!='navigation'}
    lessons={r['order']:r['id'] for r in pages.values() if r['kind']=='course'}
    edges=scope.links_for(root,pages)
    reached=len(scope.walk([lessons[101]],edges,['main','prior','related']))
    assert reached==553
    ids=qa.page_check.main_body(root/'zh-cn/labs/index.html').decode('utf8')
    assert all('/llm-from-zero'+r['link'] in lab.urls(ids) for r in lab.expected())
    book,ledger=[(root/'zh-cn'/(name+'.html')).read_text('utf8') for name in [lesson,guide]]
    for page,marks in ((book,anchors[:1]),(ledger,anchors[1:])):
        assert 'katex-error' not in page
        for mark in marks:
            assert page.count('id="'+mark+'"')==1
    urls=lab.urls(book)
    assert all('/llm-from-zero/zh-cn/'+guide+'#'+a in urls for a in anchors[1:])
    assert '/llm-from-zero/zh-cn/'+lesson+'#'+anchors[0] in lab.urls(ledger)
    assert 'class="memory-estimator"' in ledger and 'class="capacity-strip"' in ledger
    central,refs=lab.archives(site)
    assert len(central)==len(refs)==200
    result=dict(manifest=record['manifest'],links=links,nav=nav,panels=panels,
                lab_ids=len(lab.expected()),reached=reached,archives=len(refs),
                anchors=anchors,rendered=[digest(root/'zh-cn'/(n+'.html')) for n in (lesson,guide)])
    print(reached,links,len(refs),flush=True)
    write(work/'graph.json',result)


def search(work):
    site,record=locate(work)
    for script in ('tool-queues-20261226-titles.mjs','tool-queues-20261226.mjs','lab-directory-20261226.mjs'):
        subprocess.run(['node',HERE/script,work],cwd=ROOT,check=True)
    titles,rebuilt,queries=[read(work/(k+'.json')) for k in ('catalog-title-check','rebuilt-search','checked-queries')]
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert titles['entry']==rebuilt['entry']==queries['info']['index']
    assert queries['first']==queries['targets']==92 and len(queries['empty'])==3
    assert all(v['manifest']==record['manifest'] for v in (titles,rebuilt,queries['info']))
    assert not queries['changed'],queries['changed']
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,queries=queries))



def browser(work,cli):
    site,record=locate(work)
    program=SELF.with_suffix('.js')
    params=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=work.as_posix(),
                lesson=lesson,guide=guide,anchors=anchors)
    js=work/'read.js'
    js.write_text(program.read_text('utf8').replace('__CFG__',json.dumps(params)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),js)
    assert not result['errors'],result['errors'][:3]
    assert [row['width'] for row in result['visits']]==[320,390,768,1280]
    assert all(row['grid']==54 and row['units']==6 and row['exact']==3 and row['alerts']==3 for row in result['visits'])
    assert len(result['pictures'])==8
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    print(result['visits'],flush=True)
    write(work/'browser.json',dict(**result,program=digest(program),manifest=record['manifest']))


def finish(work):
    site,record=locate(work)
    result=dict(build=record,program=digest(SELF),uploaded=False)
    for name in ('graph','search','browser'):
        row=read(work/(name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    for name,row in record['logs'].items():
        assert digest(work/(name+'.log'))==row['log']
    assert result['browser']['program']==digest(SELF.with_suffix('.js'))
    for pic in result['browser']['pictures']:
        assert digest(work/pic['file'])==pic['sha256']
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in sys.argv[2:]]
    {'browser':browser,'graph':graph,'search':search,'finish':finish}[sys.argv[1]](*paths)
