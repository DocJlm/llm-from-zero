"""Recheck the final page with the same widths as the unmodified reader edition."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
BEFORE=HERE/'catalog-edition-20261227.json'
OLD=read(BEFORE)
PIN='5b8bb667ccb565e377b572d039b22efde862e1e4'
PAGE='docs/zh-cn/course/09-modern-architectures/architecture-budgets.md'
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
    assert record['tests']==840 and record['publishing']==28 and record['assets']==29
    assert OLD['temporaryRemoved'] and not OLD['uploaded']
    assert digest(JS)==OLD['beforeBudgetRepair']['program']
    return record,site


def compare_panels(pages,panels):
    # Reader history masks user paths in a saved Lab111 traceback. The component
    # displays the resulting report identity in six places. Reproduce the actual
    # reader object and account for each display before comparing the full digest.
    prior=OLD['practice']['panels']
    assert {k:v for k,v in panels.items() if k!='content_sha256'}=={
        k:v for k,v in prior.items() if k!='content_sha256'}
    assert digest(Path(entries.__file__))==OLD['practice']['baseline']
    owner=import_module('catalog-edition-20261227-project')
    fixture='docs/.vitepress/theme/data/flow-examples.json'
    raw=owner.git(ROOT,'show',PIN+':'+fixture)
    info=json.loads(raw)['sources'][1]
    report=info['path']
    assert report=='labs/111-flow-matching/results/reader-interface-v1/report.json'
    data=owner.git(ROOT,'show',PIN+':'+report)
    assert len(data)==info['bytes']==41218
    source=sha256(data).hexdigest()
    assert source==info['sha256']
    masks=owner.tools.masks(Path(owner.history.source.profile()))
    filtered,count=owner.tools.replace_home(data,masks)
    assert count==7 and len(filtered)==len(data)
    # Check against both Git IDs previously read from the isolated two-pack base.
    rid=owner.trial.identify('blob',filtered)
    assert rid=='80d2182a53deed47aec3cbf60aadb25ad6c71264'
    a,b=json.loads(data),json.loads(filtered)
    def remove_trace(d):
        return d['checks'][10]['evidence']['failure']['saved_failed_cases'][0]['saved_case'].pop('traceback')
    assert remove_trace(a)!=remove_trace(b) and a==b
    public=sha256(filtered).hexdigest()
    assert raw.count(source.encode())==1
    projected=raw.replace(source.encode(),public.encode())
    fid=owner.trial.identify('blob',projected)
    assert fid=='83d502d66c60abc4aab1dd6ef4f10f68c26958d8'
    # Never replace arbitrary digests or ignore the body of the panel.
    plain,compared=sha256(),sha256()
    locations=[]
    for row in read(entries.CATALOG):
        if row['kind'] not in ('course','paper','model','lab'):
            continue
        slug=row['slug']
        html=(pages/'zh-cn'/(slug+'.html')).read_text('utf8')
        body=html.split('<main ',1)[1].split('</main>',1)[0]
        material=entries.Panels().scan(body)
        text=json.dumps([slug,material],ensure_ascii=False)
        plain.update(text.encode())
        if source in text:
            assert slug=='course/16-multimodal/flow-matching'
            locations.extend([slug]*text.count(source))
            text=text.replace(source,public)
        compared.update(text.encode())
    assert len(locations)==6
    assert plain.hexdigest()==panels['content_sha256']
    assert compared.hexdigest()==prior['content_sha256']
    return dict(source=source,reader=public,record=report,masked=count,fileObject=rid,sidecarObject=fid,
                scope='one stored traceback',lesson=locations[0],placements=len(locations),
                authorPanels=plain.hexdigest(),readerPanels=compared.hexdigest())


def page_check(work):
    record,site=locate(work)
    prior=OLD['build']['private']
    assert temporary.git('diff','--name-only',prior,PIN,'--',*temporary.INPUTS)==PAGE
    old=subprocess.check_output(['git','show',prior+':'+PAGE],cwd=ROOT)
    now=(ROOT/PAGE).read_bytes()
    original=old.split('| 第一档的参数属于哪里'.encode(),1)
    assert len(original)==2
    expected=original[0]+b'<div class="model-comparison compact-numbers">\n\n'+'| 第一档的参数属于哪里'.encode()+original[1]
    assert expected.count(b'81,178,752** |\n')==1
    assert expected.replace(b'81,178,752** |\n',b'81,178,752** |\n\n</div>\n')==now
    assert sha256(old).hexdigest()==read(HERE/'catalog-edition-20261227-answers.json')['selections'][8]['page']
    html=site/'pages'/Path(PAGE).relative_to('docs').with_suffix('.html')
    target=html.read_text('utf8').split('id="count-output-head"',1)[1].split('</details>',1)[0]
    assert target.count('class="model-comparison compact-numbers"')==1
    assert target.count('<tr>')==7 and '61,830,912' in target
    names={p.relative_to(site/'pages').with_suffix('').as_posix() for p in (site/'pages/zh-cn').rglob('*.html')}
    assert len(names)==560
    links=runner.qa.prior.check_links(site/'pages',names)
    assert links==OLD['graph']['links']
    panels=entries.audit(site/'pages')
    evidence=compare_panels(site/'pages',panels)
    proof=dict(manifest=record['manifest'],source=PIN,before=sha256(old).hexdigest(),after=sha256(now).hexdigest(),
               links=links,panels=panels,reportCheck=evidence,render=digest(html),url=PAGE)
    write(work/'counts-page.json',proof)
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
    assert not questions['changed'] and questions['first']==questions['targets']==92
    assert questions['ranks']==OLD['search']['queries']['ranks']
    assert titles['entry']==rebuilt['entry']==questions['info']['index']
    assert all(r['index']==titles['entry'] for r in sections)
    assert [q['rows'] for q in sections]==[OLD['catalogReview']['data'][k]['rows'] for k in ('new','reading')]
    assert exact['received']['canonical']==exact['serial']['canonical']==exact['aligned']['canonical']
    assert exact['received']['canonical']==OLD['search']['equivalentContent']['received']['canonical']
    assert rebuilt['sourceSHA256']==exact['aligned']['sha256']==exact['received']['sha256']
    assert rebuilt['parts']==188 and rebuilt['documents']==9669 and max(exact['averageDifferences'])<1e-9
    write(work/'counts-search.json',dict(manifest=record['manifest'],titles=titles,queries=questions['first'],
          rebuilt=rebuilt,canonical=exact['received']['canonical'],sections=sections,
          byteIdentical=rebuilt['sourceSHA256']==OLD['search']['rebuilt']['sourceSHA256']))
    print('search',titles['pages'],rebuilt['parts'],rebuilt['documents'],flush=True)


def actual(work,cli):
    record,site=locate(work)
    http=runner.http
    script=work/'inspect-table.js'
    setting=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),updated=True)
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(setting)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'] and len(result['pictures'])==2
    old=OLD['beforeBudgetRepair']['info']['results']
    assert len(result['results'])==len(old)==16
    for row,reference in zip(result['results'],old,strict=True):
        assert (row['width'],row['font'])==(reference['width'],reference['font'])
        measured=row['observed']
        assert measured==row['preview']==reference['preview']
        assert measured['wrapped'] and not any(measured[k] for k in
                        ('split','outside','tableOverflow','clipped','pageOverflow'))
    for shot in result['pictures']:
        shot['sha256']=digest(work/shot['file'])
    write(work/'counts-browser.json',dict(browser=digest(JS),manifest=record['manifest'],visits=result))
    print('complete rows',sum(len(t['observed']['digits']) for t in result['results']),flush=True)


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
