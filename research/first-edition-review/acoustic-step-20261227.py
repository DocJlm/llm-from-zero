"""Check all seven source updates, then exercise all 27 grid values on a served build."""
from importlib import import_module
from pathlib import Path
import json
import sys
import re
from zipfile import ZipFile
import subprocess
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
script=SELF.with_name(SELF.stem+'-browser.js')
index_js=SELF.with_suffix('.mjs')
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')


def locate(work):
    site,=work.glob('pages-*')
    build=read(work/'build.json')
    assert not build['uploaded'] and build['driver']==digest(Path(owner.__file__))
    assert build['manifest']==digest(site/'manifest.json')
    assert build['tests']==829 and build['publishing']==28 and build['assets']==29
    owner.confirm(build['source'])
    return site,build


def graph(work):
    site,build=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    assert nav['from_first']==553 and nav['courses']==180 and nav['parts']==17
    files,refs=lab.archives(site)
    assert len(files)==len(refs)==200
    directory=qa.page_check.main_body(root/'zh-cn/labs/index.html').decode('utf8')
    targets=lab.expected()
    assert len(targets)==204 and all('/llm-from-zero'+r['link'] in lab.urls(directory) for r in targets)
    catalog=ROOT/'docs/.vitepress/theme/data/catalog.json'
    current={item['id']:item for item in read(catalog)}
    original=read(HERE/'model-report-versions-20261227.json')
    snapshot=original['evidence']['coverage']
    first=subprocess.check_output(['git','show',snapshot['pin']+':'+catalog.relative_to(ROOT).as_posix()],cwd=ROOT)
    before={p['id']:p for p in json.loads(first)}
    assert before.keys()==current.keys() and len(current)==560
    changed={k for k,v in current.items() if v!=before[k]}
    assert changed=={'model-'+k for k in ('tulu-post-training','gpt4-to-omni','gpt5-routing','shieldstral',
                      'voxtral-tts','voxtral-realtime')}|{'paper-voxtral-tts'}
    versions={k:v for k,v,d in original['arxiv']}
    inspected={}
    for key in sorted(changed):
        row=current[key]
        prior=before[key]
        assert all(r in row['sources'] for r in prior['sources'])
        extra=[v['url'] for v in row['sources'] if v not in prior['sources']]
        assert len(extra)==(2 if key=='model-tulu-post-training' else 1)
        path=root/'zh-cn'/(row['slug']+'.html')
        body=path.read_text('utf8')
        assert 'katex-error' not in body
        for link in extra:
            assert link in body
            m=re.fullmatch(r'https://arxiv.org/abs/([0-9.]+)(v[0-9]+)',link)
            assert m and m[2]==versions[m[1]]
        inspected[key]=dict(source=digest(ROOT/'docs/zh-cn'/(row['slug']+'.md')),links=extra)
    model=root/'zh-cn/models/voxtral-tts.html'
    text=model.read_text('utf8')
    for marker in ('id="one-frame-eight-steps"','一帧内的八次更新','0.13125','0.26875','class="katex"'):
        assert marker in text,marker
    assert text.count('id="one-frame-eight-steps"')==1
    count=sum(len(r.get('sources',[])) for r in current.values() if r['kind']=='model')
    assert count==462
    app=import_module('application-reader-20261227')
    attached={}
    for item in app.books(site):
        with ZipFile(item['file']) as z:
            assert z.testzip() is None
            for member in z.namelist():
                if member.startswith(item['label']+'/docs/zh-cn/course/15-applications/'):
                    chapter=ROOT/member.split('/',1)[1]
                    assert chapter.read_bytes()==z.read(member)
                    attached[chapter.name]=digest(chapter)
    assert len(attached)==10
    assert attached['limited-tools.md']==read(HERE/'application-query-20261227.json')['lesson']
    write(work/'step-links.json',dict(manifest=build['manifest'],nav=nav,links=links,pages=len(names),
          archives=len(refs),labEntries=len(targets),versions=inspected,chapters=attached,sources=count,catalog=digest(catalog)))
    print(links,nav,flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'steps-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 8
    checks=import_module('application-edition-20261227-reader').checks
    regression={}
    for key,stem in checks.items():
        src=HERE/(stem+'.mjs')
        subprocess.run(['node',src,work],cwd=ROOT,check=True)
        result=read(work/(key+'-sections.json'))
        assert result['index']==titles['entry'] and result['script']==digest(src)
        regression[key]=result['rows']
    assert sum(map(len,regression.values()))==97
    old_query,=[row for row in regression['cards'] if row['query']=='版本检查 暂存']
    assert old_query['rank']==1 and old_query['first'].endswith('#replay-card-inputs')
    new=HERE/'application-edition-20261227-reader.mjs'
    subprocess.run(['node',new,work],cwd=ROOT,check=True)
    extra=read(work/'application-sections.json')
    assert len(extra['rows'])==6 and extra['index']==titles['entry'] and extra['script']==digest(new)
    write(work/'steps-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections,regression=regression,extra=extra))



def browser(work,cli):
    site,build=locate(work)
    book,=[r for r in import_module('application-reader-20261227').books(site) if r['label']=='application-retrieval']
    assert len(book['retired'])==1
    cfg=dict(book=book,base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),pilot=False)
    program=work/'steps.js'
    program.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),program)
    assert not result['errors'],result['errors'][:4]
    assert len(result['pictures'])==8
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for v in result['visits']:
        assert v['fromPaper'] and v['toLab'] and not v['requests']
        assert v['zip']==book['current'] and v['previous']==book['retired'][0]
        states=v['states']
        assert len(states)==32 and states[0]==states[-1]
        assert {(z['mode'],z['n']) for z in states}=={(a,i)for a in range(3)for i in range(9)}
        for state in states:
            c=(-11,11,0)[state['mode']]
            assert state['x']==(32+c*state['n'])/160 and state['spill']<=1
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(script))
    write(work/'step-browser.json',result)
    print([(v['width'],len(v['states'])) for v in result['visits']],flush=True)


def finish(work):
    _,build=locate(work)
    graph=read(work/'step-links.json')
    browser=read(work/'step-browser.json')
    search=read(work/'steps-search.json')
    assert search['sections']['script']==digest(index_js)
    assert search['manifest']==graph['manifest']==browser['manifest']==build['manifest']
    assert browser['program']==digest(script)
    assert all(digest(work/p['file'])==p['sha256'] for p in browser['pictures'])
    assert all(digest(work/(k+'.log'))==v['log'] for k,v in build['logs'].items())
    write(work/'step-ok.json',dict(build=build,program=digest(SELF),uploaded=False,graph=graph,browser=browser,search=search))
    (work/'step-ok.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    {'search':search,'graph':graph,'browser':browser,'finish':finish}[sys.argv[1]](*[Path(x).resolve(strict=True) for x in sys.argv[2:]])
