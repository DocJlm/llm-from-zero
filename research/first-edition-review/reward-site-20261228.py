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
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import lab_archive_20261228 as archives
check=import_module('sampling-search-20261228-versions')
PIN=check.END
expected=read(HERE/'glmv-handout-20261228.json')
terms=read(HERE/'sampling-coverage-20261228-probes.json')['terms']
anchors={'papers/'+value.split('#')[0]:value.split('#')[1] for _,value in terms}
anchors.update({'papers/seed-full-duplex':'last-played-frame','labs/glmv-curriculum-sampling':'group-budget'})
timeline=HERE/'stop-preview-20261228.js'
lab='labs/130-glmv-curriculum-sampling'
HANDOUT=lab+'/glmv-curriculum-sampling-v3.zip'


def locate(work):
    record=read(work/'build.json')
    site,=work.glob('pages-*')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(v.temporary.SELF) and record['manifest']==digest(site/'manifest.json')
    assert not read(site/'manifest.json')['uploaded']
    assert record['tests']==864 and record['publishing']>=28 and record['assets']==29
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
    packages={}
    catalog=(pages/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    assert len(catalog)==201
    for line in catalog:
        h,name=line.split('  ')
        actual=site/'release'/mapping[name] if name in mapping else pages/name
        assert digest(actual)==h==digest(ROOT/'docs/public'/name),name
        packages[name]=h
    assert len(packages)==201 and packages[HANDOUT]==expected['current']
    assert len(remaining)==15
    assert all(k in files for k in anchors)
    modules=['docs/.vitepress/theme/components/'+x+'.vue' for x in
             ('StopPlayback','GlmvCurriculumLab','Glm5AsyncLab','RejectionSamplingLab')]
    modules+=['tests/reader-revisions.test.mjs','docs/.vitepress/theme/utils/stop-playback.mjs',lab+'/run.py']
    write(work/'reward-page.json',dict(manifest=record['manifest'],files=files,packages=packages,
          modules={p:digest(ROOT/p) for p in modules},links=urls,panels=panels,trace=len(remaining),traceScript=digest(Path(check.__file__))))


def search(work):
    v.search(work)
    custom(work)


def custom(work):
    rec,_=locate(work)
    subprocess.run(['node',SELF.with_suffix('.mjs'),work],cwd=ROOT,check=True)
    terms=read(work/'reward-terms.json')
    assert rec['manifest']==terms['manifest'] and terms['index']==read(work/'checked-queries.json')['info']['index']
    assert len(terms['rows'])==47 and all(x['rank']==1 for x in terms['rows'])


def run_download(file):
    assert digest(file)==expected['current'] and file.stat().st_size==expected['bytes']
    with TemporaryDirectory(prefix='glmv-http-') as tmp,ZipFile(file) as z:
        folder=Path(tmp).resolve()
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())==17
        for k in z.namelist():
            f=(folder/k).resolve()
            assert f.is_relative_to(folder)
            f.parent.mkdir(parents=True,exist_ok=True)
            with f.open('xb') as s:s.write(z.read(k))
        for row in read(folder/'MANIFEST.json')['files']:
            assert digest(folder/row['path'])==row['sha256']
        assert digest(folder/lab/'run.py')==digest(ROOT/lab/'run.py')
        archives.call(folder,lab+'/run.py','--out','labs/runs/my-run.json',stdlib=True)
        result=digest(folder/'labs/runs/my-run.json')
        assert result==expected['result']
    assert not Path(tmp).exists()
    return dict(file=digest(file),result=result,released=True)


def browser(work,cli):
    rec,site=locate(work)
    http=v.http
    base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/'
    cfg=dict(base=base,folder=work.as_posix(),terms=terms)
    def run(source,config):
        script=work/('check-'+source.name)
        script.write_text(source.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
        return http.cli_run.exercise(str(cli),script)
    with http.serve(work,site/'pages'):
        visits=run(JS,cfg)
        assert not visits['errors'],visits['errors'][:3]
        assert len(visits['panels'])==36 and len(visits['visits'])==len(visits['shots'])==6
        assert len(visits['pool'])==len(visits['files'])==2
        results=[run_download(work/row['file']) for row in visits['files']]
        print('downloads',results,flush=True)
        # The fixture probe checks external requests against the entire site origin in this build.
        audioSource=timeline.read_text('utf8')
        old='!r.url().startsWith(base)'
        assert audioSource.count(old)==1
        audioSource=audioSource.replace(old,'!r.url().startsWith('+json.dumps(base)+')')
        config=dict(base=base+'zh-cn/papers/seed-full-duplex',folder=work.as_posix())
        script=work/'seeduplex.js'
        script.write_text(audioSource.replace('__CONFIG__',json.dumps(config)),'utf8')
        timing=http.cli_run.exercise(str(cli),script)
        assert not timing['errors'] and len(timing['cases'])==48 and len(timing['sizes'])==8
    pictures={file:digest(work/file) for file in visits['shots']+timing['pictures']}
    write(work/'reward-browser.json',dict(manifest=rec['manifest'],visits=visits,timing=timing,results=results,
            pictures=pictures,script=digest(JS),timingProbe=digest(timeline)))
    print('browser',len(pictures),flush=True)


def finish(work):
    rec,site=locate(work)
    result=dict(build=rec,program=digest(SELF),baseProgram=digest(v.SELF),uploaded=False)
    for key,name in [('page','reward-page'),('browser','reward-browser'),('search','visual-search'),
                     ('terms','reward-terms'),('reading','visual-reading')]:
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
    assert result['browser']['timingProbe']==digest(timeline)
    assert result['search']['rebuilt']['documents']==9725
    style=read(work/'handout-rows.json')
    assert style['manifest']==rec['manifest'] and len(style['rows'])==24
    assert style['driver']==digest(HERE/'handout-lines-20261228.py')
    assert style['script']==digest(HERE/'handout-lines-20261228.js')
    assert style['before']==digest(ROOT/'docs/.vitepress/theme/style.css')
    for row in style['rows']:
        if 'file' in row:assert digest(work/row['file'])==row['picture']
        if 'equation' in row:assert digest(work/row['equation'])==row['formulaHash']
        if row['after']['math']:
            visible,total=row['after']['math']
            assert total<=visible+1
    for item in result['browser']['visits']['files']:
        assert digest(work/item['file'])==expected['current']
    result['proposedStyles']=style
    result['relocationInputs']=digest(HERE/'relocation_inputs.py')
    result['archiveReader']=digest(Path(archives.__file__))
    v.temporary.confirm(PIN)
    write(work/'ready.json',result)
    (work/'ready.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    {'page':page,'search':search,'custom':custom,'browser':browser,'reading':v.reading,'finish':finish}[sys.argv[1]](
        *(Path(s).resolve(strict=True) for s in sys.argv[2:]))
