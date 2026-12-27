"""Recheck the six lessons, tie example and corrected reward controls on a local author site. No release or upload."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
JS=HERE/'opening-site-20261227.js'
BEFORE=HERE/'budget-display-20261227.json'
OLD=read(BEFORE)
PIN='82bd9f65a85d8dc08656374f452df3848c226eb4'
PAGES={"103":"docs/zh-cn/course/01-understanding-models/from-base-to-assistant.md","104":"docs/zh-cn/course/01-understanding-models/prompt-retrieval-finetuning.md","106":"docs/zh-cn/course/01-understanding-models/model-size-and-openness.md","108":"docs/zh-cn/course/01-understanding-models/choose-learning-route.md","403":"docs/zh-cn/course/04-neural-networks/autograd.md","1001":"docs/zh-cn/course/10-finetuning/choosing-adaptation.md"}
temporary=import_module('temporary-pages')
runner=import_module('acoustic-step-20261227')
entries=import_module('exercise-entries')


def locate(work):
    record=read(work/'build.json')
    site,=work.glob('pages-*')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(temporary.SELF)
    assert record['manifest']==digest(site/'manifest.json')
    assert not read(site/'manifest.json')['uploaded']
    assert record['tests']==844 and record['publishing']==28 and record['assets']==29
    assert not OLD['uploaded']
    prior=read(HERE/'opening-site-20261227.json')
    assert prior['browser']['browser']==digest(JS)
    assert prior['build']['source']=='f4f7095b4fc80b826b3b4385d6bd3db4b9257e96' and not prior['uploaded']
    return record,site


def page_check(work):
    record,site=locate(work)
    pages=site/'pages'
    refs=read(HERE/'opening-cases-20261227.json')['pages']
    data={v['path']:v['sha256'] for v in refs.values()}
    data.update(read(HERE/'two-gradients-20261227.json')['pages'])
    assert set(data)==set(PAGES.values())
    renders={}
    for num,path in PAGES.items():
        html=pages/Path(path).relative_to('docs').with_suffix('.html')
        assert digest(ROOT/path)==data[path]
        renders[num]=dict(file=path,source=data[path],render=digest(html))
    for path in ['docs/zh-cn/labs/stock-infilling.md','docs/zh-cn/papers/clasi.md','docs/zh-cn/papers/seed-liveinterpret.md']:
        html=pages/Path(path).relative_to('docs').with_suffix('.html')
        renders[path]=dict(file=path,source=digest(ROOT/path),render=digest(html))
    assert 'id="stock-first-tie"' in (pages/'zh-cn/labs/stock-infilling.html').read_text('utf8')
    assert digest(ROOT/'docs/.vitepress/theme/utils/seed-audio.mjs')==read(HERE/'stream-endpoints-20261227.json')['after']['module']
    names={p.relative_to(pages).with_suffix('').as_posix() for p in (pages/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=runner.qa.prior.check_links(pages,names)
    panels=entries.audit(pages)
    assert panels['categories']==OLD['page']['panels']['categories']
    write(work/'counts-page.json',dict(manifest=record['manifest'],source=PIN,
          links=links,panels=panels,renders=renders))
    print(links,panels['content_sha256'],flush=True)


def index_check(work):
    record,site=locate(work)
    for name in ('tool-queues-20261226-titles','tool-queues-20261226','lab-directory-20261226',
                 'model-chapters-20261227','paper-companions-20261227','edition-rebuild-20261226-index'):
        script=HERE/(name+'.mjs')
        subprocess.run(['node',script,work],cwd=ROOT,check=True)
    titles=read(work/'catalog-title-check.json')
    questions=read(work/'checked-queries.json')
    rebuilt=read(work/'rebuilt-search.json')
    exact=read(work/'semantic.json')
    sections=[read(work/(name+'-terms.json')) for name in ('chapter','companion')]
    assert all(v['manifest']==record['manifest'] for v in [titles,questions['info'],rebuilt,exact,*sections])
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert questions['first']==questions['targets']==92
    assert titles['entry']==rebuilt['entry']==questions['info']['index']
    assert all(r['index']==titles['entry'] for r in sections)
    assert [q['rows'] for q in sections]==[q['rows'] for q in OLD['search']['sections']]
    assert exact['received']['canonical']==exact['serial']['canonical']==exact['aligned']['canonical']
    assert rebuilt['sourceSHA256']==exact['aligned']['sha256']==exact['received']['sha256']
    assert rebuilt['parts']==exact['received']['parts'] and rebuilt['documents']==exact['sections'] and max(exact['averageDifferences'])<1e-9
    write(work/'counts-search.json',dict(manifest=record['manifest'],titles=titles,queries=questions,
          rebuilt=rebuilt,canonical=exact['received']['canonical'],sections=sections,
          aligned=exact['aligned']['sha256'],differences=exact['averageDifferences']))
    print('search',titles['pages'],rebuilt['parts'],rebuilt['documents'],flush=True)


def actual(work,cli):
    record,site=locate(work)
    http=runner.http
    script=work/'inspect-openings.js'
    setting=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),corrected=True,
                 paths=dict({k:p[5:-3] for k,p in PAGES.items()},clasi='zh-cn/papers/clasi',live='zh-cn/papers/seed-liveinterpret'))
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(setting)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'] and len(result['pictures'])==5,result.get('errors',[])[:3]
    previous=read(HERE/'opening-site-20261227.json')['browser']['visits']
    assert result['cases']==previous['cases'] and result['tables']==previous['tables']
    assert result['reading']==previous['reading']
    for field in ['coverage','time']:
        assert result['evidence'][field]==previous['evidence'][field]
    changed=[(old,new) for old,new in zip(previous['evidence']['gain'],result['evidence']['gain'],strict=True) if old!=new]
    assert [row[0][:3] for row in changed]==[[320,5,.8],[1280,5,.8]]
    for old,new in changed:
        assert old[:3]==new[:3] and old[3].endswith('本输入仍为正') and new[3].endswith('失去正系数条件')
    assert len(result['cases'])==8 and all(r['checked']==9 for r in result['cases'])
    assert len(result['tables'])==32 and len(result['reading'])==24
    for shot in result['pictures']:
        shot['sha256']=digest(work/shot['file'])
    write(work/'counts-browser.json',dict(browser=digest(JS),manifest=record['manifest'],visits=result))
    print('conditions',sum(r['checked'] for r in result['cases']),len(result['tables']),flush=True)


def finish(work):
    record,site=locate(work)
    result=dict(program=digest(SELF),previous=digest(BEFORE),build=record,uploaded=False)
    for name in ('page','browser','search'):
        row=read(work/('counts-'+name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    assert result['browser']['browser']==digest(JS)
    for image in result['browser']['visits']['pictures']:
        assert image['sha256']==digest(work/image['file'])
    for task,meta in record['logs'].items():
        assert meta['exit']==0 and meta['log']==digest(work/(task+'.log'))
    temporary.confirm(PIN)
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    {'page':page_check,'browser':actual,'search':index_check,'finish':finish}[sys.argv[1]](
        *(Path(v).resolve(strict=True) for v in sys.argv[2:]))
