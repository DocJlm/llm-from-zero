"""Exercise seven changed pages, the exact generated search index and the historical router control."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
sources=import_module('source-six-20261227')
prior=import_module('voice-replay-20261227')
checks=prior.checks
driver=SELF.with_name(SELF.stem+'-browser.js')
new=SELF.with_suffix('.mjs')
SECTIONS={
    "models/kimi-k3": "word-pieces",
    "models/mistral-general-models": "template-calendar",
    "models/molmo-grounding": "processor-location",
    "models/mistral-early": "selected-denominator",
    "course/05-text-language/tokenizers-and-bpe": "dog-wolf-prefix",
    "course/10-finetuning/chat-templates-and-labels": "assistant-span",
    "papers/mixtral": "route-two"
}


def locate(work):
    site,=work.glob('pages-*')
    build=read(work/'build.json')
    assert not build['uploaded'] and build['driver']==digest(Path(checks.owner.__file__))
    assert build['manifest']==digest(site/'manifest.json')
    assert (build['tests'],build['publishing'],build['assets'])==(837,28,29)
    checks.owner.confirm(build['source'])
    return site,build


prior.locate=checks.locate=locate


def graph(work):
    site,build=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=checks.qa.prior.check_links(root,names)
    nav=checks.qa.walk_site(root)
    assert (nav['from_first'],nav['courses'],nav['adjacent'],nav['parts'])==(553,180,179,17)
    files,refs=checks.lab.archives(site)
    assert len(files)==len(refs)==200
    verified=sources.verify(root)
    articles={}
    for slug,id_ in SECTIONS.items():
        path=root/'zh-cn'/(slug+'.html')
        data=path.read_text('utf8')
        assert data.count('id="'+id_+'"')==1 and 'katex-error' not in data,slug
        articles[slug]=dict(id=id_,html=digest(path),lesson=digest(ROOT/'docs/zh-cn'/(slug+'.md')))
    write(work/'branches-graph.json',dict(manifest=build['manifest'],pages=len(names),links=links,nav=nav,
             sourceReport=digest(sources.SELF.with_suffix('.json')),placements=verified,articles=articles,downloads=len(files)))
    print(links,verified,flush=True)


def search(work):
    _,build=locate(work)
    prior.search(work)
    subprocess.run(['node',new,work],check=True,cwd=ROOT)
    result=read(work/'revisions-model.json')
    assert result['manifest']==build['manifest'] and result['script']==digest(new)
    assert result['index']==read(work/'steps-search.json')['titles']['entry']
    assert len(result['rows'])==7 and all(r['rank']==1 for r in result['rows'])


def browser(work,cli):
    site,build=locate(work)
    http=checks.http
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),sections=SECTIONS)
    script=work/'branches.js'
    script.write_text(driver.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:5]
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for row in result['visits']:
        assert set(row['sections'])==SECTIONS.keys()
        assert row['k3Table']['lineCount']==1
        for key in ('k3Table','dateTable'):
            assert row[key]['overflow']<=1 and row[key]['clipped']==0
        assert all(row[k] for k in ['answer','image','date','processor','reset'])
        assert row['before']['output']==row['after']['output'] and row['before']['wrong']!=row['after']['wrong']
        assert not row['requests']
    for img in result['pictures']:img['sha256']=digest(work/img['file'])
    assert len(result['pictures'])==8
    result.update(manifest=build['manifest'],script=digest(driver))
    write(work/'branches-browser.json',result)
    print([(v['width'],v['before']['output'],v['after']['output']) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    for key,name in [('graph','branches-graph'),('search','steps-search'),('previous','area-sections'),
                     ('wave','voice-sections'),('added','revisions-model'),('browser','branches-browser')]:
        part=read(work/(name+'.json'))
        assert part['manifest']==build['manifest']
        result[key]=part
    assert result['browser']['script']==digest(driver) and result['added']['script']==digest(new)
    assert result['previous']['script']==digest(prior.past.app) and result['wave']['script']==digest(prior.new)
    assert result['graph']['sourceReport']==digest(sources.SELF.with_suffix('.json'))
    assert all(r['rank']==1 for r in result['added']['rows']) and len(result['added']['rows'])==7
    for item in result['browser']['pictures']:
        assert digest(work/item['file'])==item['sha256']
    assert all(digest(work/(k+'.log'))==v['log'] for k,v in build['logs'].items())
    write(work/'branches-ok.json',result)
    (work/'branches-ok.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    {'graph':graph,'search':search,'browser':browser,'finish':finish}[sys.argv[1]](*[Path(v).resolve(strict=True) for v in sys.argv[2:]])
