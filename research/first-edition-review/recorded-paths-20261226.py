"""Run graph/search/browser/finish against a single temporary-pages.py build, in that order."""
from importlib import import_module
from pathlib import Path
import json
import re
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN="7779a61714829a159eb158d1dd3a5f8a42d849f9"
lab=import_module('lab-directory-20261226')
survey=import_module('reader-link-review')
qa=lab.qa
http=qa.page_check.http
guide='resources/index'
targets={'labs/index-reuse':'fresh-config','labs/capability-project':'two-reader-states',
         'labs/assistant-research':'two-workspaces'}
anchor='recorded-paths'
labels=ROOT/'docs/.vitepress/recorded-paths.json'


def locate(work):
    site,=work.glob('pages-*')
    record=read(work/'build.json')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(HERE/'temporary-pages.py')
    assert record['manifest']==digest(site/'manifest.json')
    assert record['tests']==761 and record['publishing']==22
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
    ledger=(root/'zh-cn'/(guide+'.html')).read_text('utf8')
    assert ledger.count('id="'+anchor+'"')==1 and 'katex-error' not in ledger
    for page,mark in targets.items():
        article=(root/'zh-cn'/(page+'.html')).read_text('utf8')
        assert article.count('id="'+mark+'"')==1 and 'katex-error' not in article
        assert '/llm-from-zero/zh-cn/'+page+'#'+mark in lab.urls(ledger)
        assert '/llm-from-zero/zh-cn/resources/#'+anchor in lab.urls(article)
    examples=import_module('relocation-20261226-examples')
    assert examples.check()==read(HERE/'relocation-20261226-examples.json')
    central,refs=lab.archives(site)
    assert len(central)==len(refs)==200
    result=dict(manifest=record['manifest'],links=links,nav=nav,panels=panels,
                lab_ids=len(lab.expected()),reached=reached,archives=len(refs),
                targets=targets,labels=digest(labels),examples=digest(HERE/'relocation-20261226-examples.json'))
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
    indexer=HERE/'edition-rebuild-20261226-index.mjs'
    subprocess.run(['node','--max-old-space-size=2200','--expose-gc',indexer,work],cwd=ROOT,check=True)
    semantic=read(work/'semantic.json')
    assert semantic['program']==digest(indexer) and semantic['manifest']==record['manifest']
    assert semantic['received']['sha256']==semantic['aligned']['sha256']==rebuilt['sourceSHA256']
    assert semantic['received']['canonical']==semantic['serial']['canonical']
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,
                                  queries=queries,content=semantic))



def browser(work,cli):
    site,record=locate(work)
    program=SELF.with_suffix('.js')
    entries=read(labels)
    checks={p:h for h,p in (s.split('  ',1) for s in (ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines())}
    for row in entries:
        assert checks[row['path']]==row['hash']
        row['file']=(ROOT/'docs/public'/row['path']).as_posix()
    old=re.findall(r'原包 +([a-f0-9]{64})',(ROOT/'docs/public/notices/reader-versions.txt').read_text('utf8'))
    assert len(old)>=3 and len(entries)==24
    params=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=work.as_posix(),
                entries=entries,targets=targets,anchor=anchor,old=old[0],
                other=checks['labs/first-four-labs/first-four-labs.zip'])
    js=work/'read.js'
    js.write_text(program.read_text('utf8').replace('__CFG__',json.dumps(params)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),js)
    assert not result['errors'],result['errors'][:3]
    assert [row['width'] for row in result['visits']]==[320,390,768,1280]
    assert all(row['active']==24 and row['locations']==3 for row in result['visits'])
    assert sum(row['files'] for row in result['visits'])==24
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
    script=SELF.with_suffix('.mjs')
    subprocess.run(['node',script,work],cwd=ROOT,check=True)
    sections=read(work/'sections.json')
    assert sections['script']==digest(script) and sections['manifest']==record['manifest']
    assert sections['index']==result['search']['titles']['entry'] and len(sections['rows'])==4
    result['search']['sections']=sections
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in sys.argv[2:]]
    {'browser':browser,'graph':graph,'search':search,'finish':finish}[sys.argv[1]](*paths)
