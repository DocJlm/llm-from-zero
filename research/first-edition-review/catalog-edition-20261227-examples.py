"""Independent edition checks added after the earlier steps rehearsal, including three site regressions."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import re
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
LAST=HERE/'model-branches-20261227-final.json'
AUTHOR=read(LAST)
PAPERS={'paper-numina-aimo','paper-claude56-score-units','paper-eliza','paper-flash-task-time'}
LATEST=read(HERE/'model-chapters-20261227-final.json')
COVERED={
    'model-claude-constitutional':4,'lab-constitutional-feedback':0,'model-glm51-glm52':1,
    'model-hunyuan-turbos':0,'model-hunyuan-t1':0,'model-kimi-k3':1,'model-mistral-general-models':3,
    'model-mistral-early':1,'model-molmo-grounding':1
}
SCENARIOS=[
    ('counted-answers-20261227','-final','area-browser','exercise'),
    ('voice-replay-20261227','','lookup-browser','browser'),
    ('model-branches-20261227','-final','branches-browser','browser')
]


def inspect_pages(reader,root,now,build):
    archived=read(HERE/'steps-edition-20261227.json')
    file='docs/.vitepress/theme/data/catalog.json'
    raw=build.git(reader,'show',archived['source']+':'+file)
    assert raw==build.git(ROOT,'show',build.stage.older.BASE+':'+file)
    intermediate=build.git(reader,'show',build.START+':'+file)
    assert intermediate==build.git(ROOT,'show',build.BASE+':'+file)
    recent={k['id']:k for k in json.loads(intermediate)}
    assert {k for k in now if recent[k]!=now[k]}==set(PAPERS)
    old={k['id']:k for k in json.loads(raw)}
    assert set(old)==set(now) and {k for k in now if old[k]!=now[k]}==set(COVERED)|set(PAPERS)
    changed={}
    for key,n in COVERED.items():
        before,after=old[key],now[key]
        assert before['slug']==after['slug'] and after['sourceChecked'][:10]=='2026-12-27'
        urls=[s['url'] for s in before['sources']]
        current=[s['url'] for s in after['sources']]
        assert set(urls)<=set(current) and len(current)-len(urls)==n
        new=[s for s in current if s not in urls]
        assert len(new)==n
        page=root/'zh-cn'/(after['slug']+'.html')
        html=page.read_text('utf8')
        assert all(url in html for url in new)
        changed[key]=dict(before=len(urls),after=len(current),new=new)
    assert sum(len(r['new']) for r in changed.values())==11
    check=import_module('source-six-20261227')
    assert digest(check.SELF)==digest(reader/check.SELF.relative_to(ROOT))
    assert digest(check.SELF.with_suffix('.json'))==AUTHOR['graph']['sourceReport']
    # The model rows are byte-equivalent in the two catalogs. Read the original
    # metadata with its original hash, then compare all placements in this HTML.
    assert all(recent[k]==v for k,v in now.items() if v['kind']=='model')
    keep=check.sweep.CATALOG
    with TemporaryDirectory() as folder:
        frozen=Path(folder)/'catalog.json'
        frozen.write_bytes(intermediate)
        try:
            check.sweep.CATALOG=frozen
            sources=check.verify(root)
        finally:
            check.sweep.CATALOG=keep
    assert sources==AUTHOR['graph']['placements']
    pages={}
    for slug,rec in AUTHOR['graph']['articles'].items():
        article=reader/'docs/zh-cn'/(slug+'.md')
        html=root/'zh-cn'/(slug+'.html')
        assert digest(article)==rec['lesson']
        data=html.read_text('utf8')
        assert data.count('id="'+rec['id']+'"')==1
        pages[slug]=dict(heading=rec['id'],source=digest(article),html=digest(html))
    # Compare all markdown edits, not only the ones that changed frontmatter.
    six=read(HERE/'counted-answers-20261227-final.json')['graph']
    wave='course/16-multimodal/speech-generation-dialogue'
    updated=set(pages)|set(six['lessons'])|{wave}
    start=archived['source']
    edited=build.git(reader,'diff','--name-only',start,'HEAD','--','docs/zh-cn').decode().splitlines()
    newer={f'docs/zh-cn/{now[key]["slug"]}.md' for key in PAPERS}|set(LATEST['rendered']['docs'])
    own={f'docs/zh-cn/{slug}.md' for slug in updated}
    assert len(own)==14 and len(newer)==8 and set(edited)==own|newer
    assert set(build.git(reader,'diff','--name-only',build.START,'HEAD','--','docs/zh-cn').decode().splitlines())==newer
    assert now['model-claude-constitutional']['versions']==[
        'Constitutional AI研究模型（2022）','Claude原则说明（2023）','Claude 原则文本 v1、v2（2026）']
    for slug in sorted(updated):
        name='docs/zh-cn/'+slug+'.md'
        raw=(reader/name).read_bytes()
        former=build.git(reader,'show',start+':'+name)
        assert raw!=former and raw==(ROOT/name).read_bytes()
        page=root/'zh-cn'/(slug+'.html')
        html=page.read_text('utf8')
        anchors=re.findall(r'\{#([\w-]+)\}',raw.decode())
        assert all(html.count('id="'+a+'"')==1 for a in anchors),slug
        if slug in six['lessons']:
            assert all(u in html for u in six['additions'][slug])
        if slug==wave:
            assert 'D03-0011' in html and html.count('class="wave-lookup"')==1
        pages.setdefault(slug,dict(source=digest(reader/name),html=digest(page)))
        pages[slug].update(previous=sha256(former).hexdigest(),anchors=anchors)
    assert len(pages)==14 and sum(len(v) for v in six['additions'].values())==5
    return dict(sources=sources,changes=changed,articles=pages)


def exercises(work,site,reader):
    # Keep the old receipt's input version, but obtain every run input from the independent checkout.
    data=read(site/'manifest.json')
    released={r['path']:r['name'] for r in data['release']}
    def archive(name):
        src=reader/'docs/public'/name
        file=site/'release'/released[name] if name in released else site/'pages'/name
        assert digest(src)==digest(file)
        return file
    answer=import_module('answer-mask-20261227')
    score=read(HERE/'answer-mask-20261227.json')
    assert digest(reader/answer.SELF.relative_to(ROOT))==score['driver']==digest(answer.SELF)
    book=archive(answer.ARCHIVE.removeprefix('docs/public/'))
    assert digest(book)==score['archive']
    assert digest(reader/answer.CODE)==score['code']
    answer.ROOT=reader
    def loaded(name):
        assert name in (answer.ARCHIVE,answer.CODE)
        return book.read_bytes() if name==answer.ARCHIVE else (reader/name).read_bytes()
    answer.read_git=loaded
    # Two interpreters, all masks and gradient checks are compared to the immutable previous result.
    assert answer.check((reader/answer.LESSON).read_text('utf8'))==score
    wave=archive('labs/speech-generation/speech-generation.zip')
    control=read(reader/'research/first-edition-review/voice-files-20261227.json')
    assert control['versions']['archives'][0]['sha256']==digest(wave)
    section=(reader/'docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md').read_text('utf8')
    snippet=section.split('{#wave-requests}',1)[1].split('```python\n',1)[1].split('```',1)[0]
    assert sha256(snippet.encode()).hexdigest()==control['versions']['snippet']
    with TemporaryDirectory(dir=work,prefix='voice-') as name:
        folder=Path(name)
        path='research/first-edition-review/part16-voice-record/trials.json'
        with ZipFile(wave) as z:
            assert z.testzip() is None
            raw=z.read('speech-generation/'+path)
            assert sha256(raw).hexdigest()==control['trials']==digest(reader/path)
            for f,v in control['selected'].items():
                pos='labs/generated-speech/'+f
                assert sha256(z.read('speech-generation/docs/public/'+pos)).hexdigest()==digest(site/'pages'/pos)==v['flac']
        (folder/path).parent.mkdir(parents=True)
        (folder/path).write_bytes(raw)
        (folder/'find_runs.py').write_text(snippet,'utf8')
        output=subprocess.check_output([sys.executable,'-I','-B','find_runs.py'],cwd=folder).decode().splitlines()
        assert output==control['versions']['output']
    assert not folder.exists() and len(control['selected'])==29
    return dict(answer=dict(zip=digest(book),lesson=score['example'],cases=len(score['cases']),outputs=score['observed'],
                            runsFromStagedBytes=True),wave=dict(zip=digest(wave),flac=29,output=output,removed=True))


def queries(work,record,titles,reader):
    cases=[]
    for (stem,suffix,_,_),key,out,n in zip(SCENARIOS,['previousTerms','voice','models'],
                                             ['area-sections','voice-sections','revisions-model'],[7,4,7],strict=True):
        path=HERE/(stem+'.mjs')
        script=reader/path.relative_to(ROOT)
        assert digest(script)==digest(path)==LATEST[key]['script']
        subprocess.run(['node',script,work],cwd=reader,check=True)
        observed=read(work/(out+'.json'))
        assert observed['manifest']==record['manifest'] and observed['commit']==record['source']
        assert observed['index']==titles['entry'] and observed['script']==digest(script)
        assert len(observed['rows'])==n and all(r['rank']==1 for r in observed['rows'])
        assert observed['rows']==LATEST[key]['rows']
        cases.append(observed)
    return cases


def browsers(work,cli):
    review=import_module('catalog-edition-20261227-reader')
    site,record,_=review.locate(work)
    reader,_=review.build.locate(work)
    items=[]
    for stem,suffix,out,name in SCENARIOS:
        path=HERE/(stem+suffix+'.json')
        baseline=read(path)
        module=import_module(stem)
        assert digest(Path(module.__file__))==baseline['program']
        runner=getattr(module,name)
        driver=module.browser if name=='exercise' else module.driver
        assert digest(driver)==digest(reader/driver.relative_to(ROOT))==baseline['browser']['script']
        # In addition to the normal staged files, the voice test uses the original WAVs as private inputs.
        if out=='lookup-browser':
            public=reader/module.sample
            clip=public/'D03-0011.flac'
            raw=review.build.git(ROOT,'show',review.build.PIN+':'+clip.relative_to(reader).as_posix())
            assert digest(clip)==sha256(raw).hexdigest()==digest(site/'pages/labs/generated-speech/D03-0011.flac')
            assert digest(reader/'research/first-edition-review/part16-voice-record/trials.json')==digest(HERE/'part16-voice-record/trials.json')
        folder=work/('case-'+out)
        folder.mkdir(exist_ok=True)
        test=folder/(out+'.json')
        if not test.exists():
            module.locate=module.checks.locate=lambda _: (site,record)
            if out=='lookup-browser':
                # Only the public FLAC comes from the new checkout. Keep the local WAV controls separate.
                original=module.sample
                try:
                    module.sample=public.resolve(strict=True)
                    assert ROOT/module.sample==public
                    runner(folder,cli)
                finally:
                    module.sample=original
            else:
                runner(folder,cli)
        observed=read(test)
        assert observed['manifest']==record['manifest'] and not observed['errors']
        assert observed['script']==digest(driver)
        assert len(observed['visits'])==4
        assert observed['visits']==baseline['browser']['visits'],out
        if out=='lookup-browser':assert observed['inputs']==baseline['browser']['inputs']
        assert [v['file'] for v in observed['pictures']]==[v['file'] for v in baseline['browser']['pictures']]
        items.append(dict(group=out,source=digest(path),output=observed))
        print(out,'checked',len(observed['pictures']),flush=True)
    write(work/'new-browser-checks.json',dict(manifest=record['manifest'],cases=items,driver=digest(SELF)))


def collect(work,result):
    data=read(work/'new-browser-checks.json')
    assert data['manifest']==result['manifest'] and data['driver']==digest(SELF)
    assert len(data['cases'])==3
    pictures=[]
    for row,(stem,suffix,out,_) in zip(data['cases'],SCENARIOS,strict=True):
        assert row['group']==out and row['source']==digest(HERE/(stem+suffix+'.json'))
        proof=row['output']
        assert not proof['errors'] and proof['manifest']==result['manifest']
        for pic in proof['pictures']:
            f=work/('case-'+out)/pic['file']
            assert digest(f)==pic['sha256']
            pictures.append(f)
    assert len(set(pictures))==len(pictures)==17
    assert len(result['search']['recent'])==3
    assert result['graph']['changes']['sources']['placements']==473
    assert result['graph']['examples']['wave']['flac']==29
    result['newBrowserChecks']=data
    result['latestInput']=digest(LAST)
    result['recentTests']=8
