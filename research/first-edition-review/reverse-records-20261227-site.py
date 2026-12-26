"""Local site QA. Run graph, search and browser, then finish on the same temporary-pages.py folder."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='471f1b8cd043e4336a3872e7a08e4af6bc4fe975'
lab=import_module('lab-directory-20261226')
survey=import_module('reader-link-review')
qa=lab.qa
http=qa.page_check.http
targets={'course/02-computer-python/variables-branches-loops':['read-backwards'],
         'course/11-reinforcement/baselines-values-advantages':['reverse-advantage']}
proof=HERE/'reverse-records-20261227.json'
labnotes=import_module('reverse-records-20261227')


def locate(work):
    site,=work.glob('pages-*')
    record=read(work/'build.json')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(HERE/'temporary-pages.py')
    assert record['manifest']==digest(site/'manifest.json')
    assert record['tests']==775 and record['publishing']==28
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
    for page,marks in targets.items():
        article=(root/'zh-cn'/(page+'.html')).read_text('utf8')
        assert all(article.count('id="'+k+'"')==1 for k in marks) and 'katex-error' not in article
    central,refs=lab.archives(site)
    assert len(central)==len(refs)==200
    inputs=read(proof)['inputs']
    assert all(digest(ROOT/k)==v for k,v in inputs.items())
    result=dict(manifest=record['manifest'],links=links,nav=nav,panels=panels,archives=len(refs),
                targets=targets,fixture=digest(proof),inputs=inputs)
    print(links,len(refs),flush=True)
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
                targets=targets,cases=read(proof)['basic'],
                examples=[labnotes.source(labnotes.BASIC,'range(len(records) - 1, -1, -1)').strip(),
                          labnotes.source(labnotes.ADV,'range(reward.shape[1] - 1, -1, -1)').strip()])
    js=work/'read.js'
    js.write_text(program.read_text('utf8').replace('__CFG__',json.dumps(params)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),js)
    assert not result['errors'],result['errors'][:3]
    assert [row['width'] for row in result['visits']]==[320,390,768,1280]
    assert all(row['cases']==12 and row['snippets']==2 and row['reset'] and row['states']>=30 for row in result['visits'])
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
