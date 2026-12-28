"""Audit the local e271a618b stage. No remote upload, server or tag persists."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
JS=HERE/(SELF.stem+'-browser.js')
PIN='e271a618b52e334df1e3ccd96a4e38aa18342ca7'
temporary=import_module('temporary-pages')
runner=import_module('acoustic-step-20261227')
entries=import_module('exercise-entries')
http=runner.http
prior=read(HERE/'endpoints-site-20261228.json')
links={'papers/pixtral':'turn-weight','papers/glimmer-grounding':'point-precision',
       'papers/mistral-ocr':'two-votes','papers/hunyuan-ocr10':'box-order',
       'papers/hunyuan-ocr15':'answer-denominators','labs/seat-map-packing':'seat-history',
       'labs/document-blocks':'combine-regions','labs/crop-coordinates':'crop-to-original',
       'course/01-understanding-models/prompt-retrieval-finetuning':'handbook-budget',
       'course/04-neural-networks/autograd':'hold-one-branch',
       'course/10-finetuning/lora-low-rank-updates':'packed-input-rank',
       'papers/bge-m3':'query-weights','papers/minimax-speech':'weights'}
search_stems=('tool-queues-20261226-titles','tool-queues-20261226','lab-directory-20261226',
              'model-chapters-20261227','paper-companions-20261227','edition-rebuild-20261226-index',SELF.stem)


def locate(work):
    build=read(work/'build.json')
    site,=work.glob('pages-*')
    assert build['source']==PIN and not build['uploaded'] and build['driver']==digest(temporary.SELF)
    assert build['manifest']==digest(site/'manifest.json') and not read(site/'manifest.json')['uploaded']
    assert build['tests']==849 and build['publishing']==28 and build['assets']==29
    return build,site


def page(work):
    build,site=locate(work)
    pages=site/'pages'
    files={}
    for slug,anchor in links.items():
        path='zh-cn/'+slug
        html=pages/(path+'.html')
        data=html.read_text('utf8')
        assert data.count('id="'+anchor+'"')==1 and 'class="katex-error"' not in data,slug
        files[slug]=dict(source=digest(ROOT/'docs'/(path+'.md')),html=digest(html),anchor=anchor)
    crop=(pages/'zh-cn/labs/crop-coordinates.html').read_text('utf8')
    assert crop.count('id="沿着裁切顺序换算一次"')==1
    smol=(pages/'zh-cn/models/smolvlm.html').read_text('utf8')
    assert '/labs/crop-coordinates#crop-to-original"' in smol
    names={p.relative_to(pages).with_suffix('').as_posix() for p in (pages/'zh-cn').rglob('*.html')}
    assert len(names)==560
    urls=runner.qa.prior.check_links(pages,names)
    panels=entries.audit(pages)
    assert panels['categories']==prior['page']['panels']['categories']
    mapping={x['path']:x['name'] for x in read(site/'manifest.json')['release']}
    packages={}
    prev=read(HERE/'vision-downloads-20261228.json')
    for name,ref in prev['packages'].items():
        path='labs/'+name+'/'+name+'.zip'
        actual=site/'release'/mapping[path] if path in mapping else pages/path
        assert digest(actual)==ref['archive']==digest(ROOT/'docs/public'/path)
        packages[path]=ref['archive']
    modules=['docs/.vitepress/theme/components/'+x+'.vue' for x in ('TurnWeight','PointPrecision')]
    modules+=['tests/vision-scores.test.mjs','docs/.vitepress/theme/utils/vision-scores.mjs']
    write(work/'visual-page.json',dict(manifest=build['manifest'],files=files,packages=packages,
          modules={p:digest(ROOT/p) for p in modules},links=urls,panels=panels))
    print('links',urls,'exercises',panels['categories'],'packages',len(packages),flush=True)


def search(work):
    record,_=locate(work)
    for stem in search_stems:
        subprocess.run(['node',HERE/(stem+'.mjs'),work],cwd=ROOT,check=True)
    titles=read(work/'catalog-title-check.json')
    questions=read(work/'checked-queries.json')
    rebuilt=read(work/'rebuilt-search.json')
    exact=read(work/'semantic.json')
    sections=[read(work/(name+'-terms.json')) for name in ('chapter','companion')]
    more=read(work/'visual-terms.json')
    assert all(v['manifest']==record['manifest'] for v in [titles,questions['info'],rebuilt,exact,more,*sections])
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert questions['first']==questions['targets']==92 and len(questions['empty'])==3
    assert titles['entry']==rebuilt['entry']==questions['info']['index']==more['index']
    assert all(r['index']==titles['entry'] for r in sections)
    assert all(row['rank']==1 for group in sections for row in group['rows'])
    assert exact['received']['canonical']==exact['serial']['canonical']==exact['aligned']['canonical']
    assert rebuilt['sourceSHA256']==exact['aligned']['sha256']==exact['received']['sha256']
    assert rebuilt['parts']==exact['received']['parts']==more['parts']
    assert rebuilt['documents']==exact['sections'] and max(exact['averageDifferences'])<1e-9
    write(work/'visual-search.json',dict(manifest=record['manifest'],titles=titles,queries=questions,
          rebuilt=rebuilt,semantic=exact,sections=sections,more=more,
          scripts={s:digest(HERE/(s+'.mjs')) for s in search_stems}))
    print('search',titles['pages'],rebuilt['parts'],rebuilt['documents'],flush=True)


def browser(work,cli):
    record,site=locate(work)
    script=work/'check-score.js'
    setting=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix())
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(setting)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:4]
    assert len(result['pictures'])==6 and len(result['shapes'])==16
    assert len(result['history'])==24 and len(result['regions'])==18
    assert len(result['moves'])==24 and len(result['points'])==102
    assert len(result['links'])==9 and len(result['meter'])==32
    assert result['slider']==dict(width=272,scroll=272,margin='0px',track=272)
    assert all(x['columns'] in [2,4] for x in result['shapes'] if x['id']=='weight')
    for shot in result['pictures']:shot['sha256']=digest(work/shot['file'])
    version=subprocess.check_output(['node',str(cli),'--version']).decode().strip()
    write(work/'visual-browser.json',dict(browser=digest(JS),manifest=record['manifest'],cli=version,visits=result))
    print('checks',{k:len(v) for k,v in result.items()},flush=True)



def reading(work,cli):
    record,site=locate(work)
    sample=import_module('catalog-edition-20261227-practice')
    cat=ROOT/'docs/.vitepress/theme/data/catalog.json'
    prompts=sample.probes(read(cat))
    args=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=work.as_posix(),probes=prompts)
    script=work/'open-replies.js'
    script.write_text(sample.JS.read_text('utf8').replace('__CONFIG__',json.dumps(args)),'utf8')
    with http.serve(work,site/'pages'):
        visits=http.cli_run.exercise(str(cli),script)
        assert not visits['errors'] and len(visits['visits'])==34 and len(visits['pictures'])==6
        assert {(s['width'],s['slug']) for s in visits['visits']}=={
            (width,slug) for width in (320,1280) for slug,_,_ in prompts}
        assert all(v['visible'] and v['opened'] and v['closed'] and v['overflow']<=1 for v in visits['visits'])
        for p in visits['pictures']:p['sha256']=digest(work/p['file'])
        print('opened',len(visits['visits']),flush=True)
        route=http.exercise(work,cli)
    write(work/'visual-reading.json',dict(manifest=record['manifest'],script=digest(sample.JS),catalog=digest(cat),
          rubric=digest(Path(sample.__file__)),routeTest=digest(HERE/'routes-ui.js'),
          server=digest(Path(http.__file__)),answers=visits,routes=route))



def library(work,cli):
    record,site=locate(work)
    source=HERE/(SELF.stem+'-landing.js')
    script=work/'library.js'
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/')
    script.write_text(source.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'] and len(result['controls'])==2
    assert all('0.16' in row['caption'] for row in result['controls'])
    write(work/'visual-library.json',dict(script=digest(source),manifest=record['manifest'],result=result))
    print(result,flush=True)

def finish(work):
    record,site=locate(work)
    earlier=SELF.with_name(SELF.stem+'-before.json')
    assert read(earlier)['passed'] is False and read(earlier)['build']['source']=='ece3e81a8c1e71fbe3fd9711b60775e41ffb9c8e'
    result=dict(program=digest(SELF),build=record,uploaded=False,previousFailure=digest(earlier))
    for name in ('page','browser','search','reading','library'):
        row=read(work/('visual-'+name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    assert result['browser']['browser']==digest(JS)
    for image in result['browser']['visits']['pictures']:
        assert image['sha256']==digest(work/image['file'])
    for image in result['reading']['answers']['pictures']:
        assert image['sha256']==digest(work/image['file'])
    assert result['library']['script']==digest(HERE/(SELF.stem+'-landing.js'))
    controls=result['library']['result']['controls']
    assert all(abs(x['returned']-x['heading'])<5 for x in controls)
    result['correctLabelAtLanding']=all('0.16' in x['atLink'] for x in controls)
    for task,meta in record['logs'].items():
        assert meta['exit']==0 and meta['log']==digest(work/(task+'.log'))
    for key,sha in result['search']['scripts'].items():assert sha==digest(HERE/(key+'.mjs'))
    assert result['search']['more']['script']==digest(SELF.with_suffix('.mjs'))
    for slug,entry in result['page']['files'].items():
        assert entry['source']==digest(ROOT/('docs/zh-cn/'+slug+'.md'))
        assert entry['html']==digest(site/('pages/zh-cn/'+slug+'.html'))
    temporary.confirm(PIN)
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    {'page':page,'browser':browser,'search':search,'reading':reading,'library':library,'finish':finish}[sys.argv[1]](
        *(Path(v).resolve(strict=True) for v in sys.argv[2:]))
