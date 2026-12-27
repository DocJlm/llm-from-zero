"""Inspect the revised downloads, chapter snippets and guide using the served website."""
from importlib import import_module
from pathlib import Path
import json
import sys
from zipfile import ZipFile
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
script=SELF.with_name(SELF.stem+'-browser.js')
pack=import_module('application-packs-20261227')
lab=import_module('lab-directory-20261226')
qa=lab.qa
http=qa.page_check.http
owner=import_module('temporary-pages')


def locate(work):
    site,=work.glob('pages-*')
    build=read(work/'build.json')
    assert not build['uploaded'] and build['driver']==digest(Path(owner.__file__))
    assert build['manifest']==digest(site/'manifest.json')
    assert build['tests']>=822 and build['publishing']==28 and build['assets']==29
    owner.confirm(build['source'])
    return site,build


def books(site):
    rows=read(ROOT/pack.INDEX)
    assert len(rows)==2
    result=[]
    for row in rows:
        path=row['path']
        name=Path(path).stem
        item=(site/'release'/Path(path).name) if name=='application-retrieval' else site/'pages'/path
        assert digest(item)==row['current']==digest(ROOT/'docs/public'/path)
        assert row['bytes']==item.stat().st_size
        result.append(dict(row,label=name,file=item.as_posix()))
    return result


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
    links_in_directory=set(lab.urls(directory))
    entries=lab.expected()
    assert len(entries)==204 and all('/llm-from-zero'+r['link'] in links_in_directory for r in entries)
    for name in names:
        assert 'katex-error' not in (root/(name+'.html')).read_text('utf8')
    sections={}
    expected=read(HERE/'lab-interpreters-20261227.json')
    for row in books(site):
        book=row['label']
        assert expected['packages'][book]==row['current']
        with ZipFile(row['file']) as z:
            assert z.testzip() is None
            keys=[n for n in z.namelist() if n.startswith(book+'/'+pack.LESSONS)]
            for k in keys:
                part=k[len(book)+1:]
                raw=z.read(k)
                assert raw==(ROOT/part).read_bytes()
                page=Path(part).relative_to('docs').with_suffix('.html')
                body=(root/page).read_text('utf8')
                assert row['path'] in body or Path(row['path']).name in body,(part,book)
                sections[Path(part).stem]=pack.sha(raw)
    assert len(sections)==10
    assert all(sections[Path(k).stem]==v for k,v in expected['docs'].items())
    guide=root/'notices/reader-versions.txt'
    assert digest(guide)==digest(ROOT/pack.GUIDE)
    write(work/'application-links.json',dict(nav=nav,links=links,archives=len(refs),pages=len(names),
          labEntries=len(entries),chapters=sections,guide=digest(guide),versions=read(ROOT/pack.INDEX),manifest=build['manifest']))
    print(links,nav,flush=True)


def browser(work,cli):
    site,build=locate(work)
    prior=read(HERE/'reader-paths-20261214.json')['archives']
    items=books(site)
    original=prior[items[0]['path']]['original']
    cfg=dict(books=items,original=original,base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix())
    task=work/'exercise.js'
    task.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),task)
    print(result['errors'][:5],flush=True)
    assert not result['errors'] and len(result['pictures'])==4
    assert [v['width'] for v in result['visits']]==[320,390,768,1280]
    for visit in result['visits']:
        assert visit['fromLabDirectory'] and visit['answerOpened']
        assert not visit['requests'] and len(visit['lessons'])==4
        assert [r['kind'] for r in visit['states']]==['retired','original','retired','current','current']
        assert [r['counts'] for r in visit['states']]==[0,0,0,0,1]
        assert max(r['spill'] for r in visit['states']+visit['lessons'])<=1
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    result.update(manifest=build['manifest'],program=digest(script))
    write(work/'application-browser.json',result)


def finish(work):
    _,build=locate(work)
    graph=read(work/'application-links.json')
    browser=read(work/'application-browser.json')
    assert graph['manifest']==browser['manifest']==build['manifest']
    assert browser['program']==digest(script)
    assert all(digest(work/p['file'])==p['sha256'] for p in browser['pictures'])
    assert all(digest(work/(k+'.log'))==v['log'] for k,v in build['logs'].items())
    write(work/'application-ok.json',dict(build=build,program=digest(SELF),uploaded=False,graph=graph,browser=browser))
    (work/'application-ok.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    {'graph':graph,'browser':browser,'finish':finish}[sys.argv[1]](*[Path(x).resolve(strict=True) for x in sys.argv[2:]])
