"""One temporary Pages build, tied to the author commit. No publication or remote mutation."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
v=import_module('visual-scoring-site-20261228')
check=import_module('selection-versions-20261228')
PIN=check.END
expected=read(HERE/'selection-units-20261228.json')
ticket=read(HERE/'ticket-replay-20261228.json')['verdicts']
counts=read(HERE/'branch-counts-20261228.json')
anchors={
    "papers/codestral-embed": "equal-gain",
    "papers/devstral-agents": "sampling-unit",
    "papers/shieldstral": "dataset-f1",
    "labs/gallery-labels": "pool-counts",
    "papers/leanstral": "newly-solved",
    "labs/proof-contract": "verifier-denominator",
    "papers/numina-aimo": "vote-filter",
    "papers/magistral": "uneven-microbatches",
    "papers/maxproof": "tie-branches",
    "papers/phi-speech-inputs": "audio-boundary",
    "labs/graph-paths": "broken-link"
}


def locate(work):
    record=read(work/'build.json')
    site,=work.glob('pages-*')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(v.temporary.SELF) and record['manifest']==digest(site/'manifest.json')
    assert not read(site/'manifest.json')['uploaded']
    assert record['tests']>=858 and record['publishing']>=28 and record['assets']==29
    return record,site


v.locate=locate


def page(work):
    record,site=locate(work)
    _,remaining,revised=check.audit()
    pages=site/'pages'
    files={}
    for path,sha in revised.items():
        name=path.removeprefix('docs/zh-cn/').removesuffix('.md')
        html=pages/('zh-cn/'+name+'.html')
        text=html.read_text('utf8')
        assert 'class="katex-error"' not in text and digest(ROOT/path)==sha
        anchor=anchors.get(name)
        if anchor:assert text.count('id="'+anchor+'"')==1,(name,anchor)
        files[name]=dict(source=sha,html=digest(html),anchor=anchor)
    names={p.relative_to(pages).with_suffix('').as_posix() for p in (pages/'zh-cn').rglob('*.html')}
    assert len(names)==560
    urls=v.runner.qa.prior.check_links(pages,names)
    panels=v.entries.audit(pages)
    print('links',urls,'exercises',panels['categories'],flush=True)
    for key,before in v.prior['page']['panels']['categories'].items():
        now=panels['categories'][key]
        assert all(now[field]==before[field] for field in before if field!='additional')
        assert now['additional']>=before['additional']
    mapping={x['path']:x['name'] for x in read(site/'manifest.json')['release']}
    packages={'labs/'+k+'/'+k+'.zip':val['archive'] for k,val in expected['packages'].items()}
    packages['labs/proof-contract/proof-contract.zip']=ticket['archive']
    packages['labs/operation-order/operation-order-v1.zip']=counts['operation']['archive']
    for path,h in packages.items():
        actual=site/'release'/mapping[path] if path in mapping else pages/path
        assert digest(actual)==h==digest(ROOT/'docs/public'/path)
    modules=['docs/.vitepress/theme/components/'+x+'.vue' for x in ('RepairWeights','GalleryLabelLab','PhiPairing','ProofContractLab')]
    modules+=['tests/evaluation-units.test.mjs','docs/.vitepress/theme/utils/evaluation-units.mjs',
              'docs/.vitepress/theme/data/repair-weights.json']
    write(work/'selection-page.json',dict(manifest=record['manifest'],files=files,packages=packages,
          modules={p:digest(ROOT/p) for p in modules},links=urls,panels=panels,trace=len(remaining),traceScript=digest(Path(check.__file__))))


def search(work):
    v.search(work)
    custom(work)


def custom(work):
    rec,_=locate(work)
    subprocess.run(['node',SELF.with_suffix('.mjs'),work],cwd=ROOT,check=True)
    terms=read(work/'selection-terms.json')
    assert rec['manifest']==terms['manifest'] and terms['index']==read(work/'checked-queries.json')['info']['index']
    assert len(terms['rows'])==16 and all(x['rank']==1 for x in terms['rows'])


def browser(work,cli):
    rec,site=locate(work)
    http=v.http
    script=work/'check-selection.js'
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),
                expected=dict(repos=expected['repositories'],groups=expected['packages']['gallery-labels']['cabinets'],
                              proof=ticket['decisions'],anchors=anchors))
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,site/'pages'):
        visits=http.cli_run.exercise(str(cli),script)
    assert not visits['errors'],visits['errors'][:4]
    assert (len(visits['shapes']),len(visits['repos']),len(visits['groups']),len(visits['proof']))==(24,26,32,20)
    assert len(visits['panels'])==30 and len(visits['headings'])==len(anchors)
    assert len(visits['screens'])==6
    pictures={name:digest(work/name) for name in visits['screens']}
    version=subprocess.check_output(['node',str(cli),'--version']).decode().strip()
    write(work/'selection-browser.json',dict(manifest=rec['manifest'],cli=version,visits=visits,pictures=pictures,script=digest(JS)))
    print('browser',{k:len(val) for k,val in visits.items()},flush=True)


def finish(work):
    rec,site=locate(work)
    result=dict(build=rec,program=digest(SELF),baseProgram=digest(v.SELF),uploaded=False)
    for key,name in [('page','selection-page'),('browser','selection-browser'),('search','visual-search'),
                     ('terms','selection-terms'),('reading','visual-reading')]:
        val=read(work/(name+'.json'))
        assert val['manifest']==rec['manifest']
        result[key]=val
    assert result['terms']['script']==digest(SELF.with_suffix('.mjs'))
    assert result['browser']['script']==digest(JS)
    assert result['page']['traceScript']==digest(Path(check.__file__))
    for k,h in result['page']['modules'].items():assert digest(ROOT/k)==h
    for img,h in result['browser']['pictures'].items():assert digest(work/img)==h
    for img in result['reading']['answers']['pictures']:assert digest(work/img['file'])==img['sha256']
    for s,h in result['search']['scripts'].items():assert digest(HERE/(s+'.mjs'))==h
    for name,log in rec['logs'].items():assert log['exit']==0 and log['log']==digest(work/(name+'.log'))
    attempt=read(work/'style-lines.json')
    base=HERE/'selection-lines-20261228'
    assert attempt['manifest']==rec['manifest'] and attempt['driver']==digest(base.with_suffix('.js'))
    assert attempt['program']==digest(base.with_suffix('.py'))
    for row in attempt['rows']:
        if row['file']:assert row['picture']==digest(work/row['file'])
    result['stylePreview']=attempt
    v.temporary.confirm(PIN)
    write(work/'ready.json',result)
    (work/'ready.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    {'page':page,'search':search,'custom':custom,'browser':browser,'reading':v.reading,'finish':finish}[sys.argv[1]](
        *(Path(s).resolve(strict=True) for s in sys.argv[2:]))
