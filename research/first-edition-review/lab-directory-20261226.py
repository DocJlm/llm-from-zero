"""Verify 204 source numbers against the experiment directory, links and current archives."""
from collections import Counter
from hashlib import sha256
from html import unescape
from importlib import import_module
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='0f9e6425cd33d0cf80754e8815c0c42e0042d765'
qa=import_module('tool-queues-20261226')
prior=read(HERE/'course-finder-20261226.json')
http=qa.page_check.http
catalog=read(qa.prior.scope.SITE.CATALOG)
base='/llm-from-zero'


def locate(work):
    site=Path((work/'root.txt').read_text('utf8')).resolve(strict=True)
    assert site.parent.parent==work and site.parent.name.startswith('payload-')
    mark=read(work/'build.json')
    assert mark['source']==PIN and mark['uploaded'] is False
    assert mark==read(site.parent/'build.json')
    assert mark['manifest']==digest(site/'manifest.json')==digest(work/'manifest.json')
    assert mark['driver']==digest(SELF.with_name(SELF.stem+'-build.py'))
    return site,mark


def expected():
    rows=[]
    for r in catalog:
        if r['kind']=='lab':
            code=int(r['code'].split('/')[1].split('-')[0])
            rows.append(dict(lab=code,link=r['link'],fragment=None))
    courses={r['order']:r for r in catalog if r['kind']=='course'}
    for r in read(ROOT/'docs/.vitepress/theme/data/course-labs.json'):
        course=courses[r['lesson']]
        rows.append(dict(lab=r['lab'],link=course['link']+'#'+r['fragment'],fragment=r['fragment']))
    assert sorted(r['lab'] for r in rows)==list(range(1,205))
    assert len({r['link'] for r in rows})==len(rows)
    return rows


def urls(article):
    return [unquote(unescape(x)) for x in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',article)]


def archives(site):
    manifest=read(site/'manifest.json')
    files={v['path']:site/'release'/v['name'] for v in manifest['release']}
    assert len(files)==29
    central={}
    refs={}
    sums=site/'pages/labs/archive-checksums.txt'
    assert digest(sums)==digest(ROOT/'docs/public/labs/archive-checksums.txt')
    for row in sums.read_text('utf8').splitlines():
        key,rel=row.split('  ',1)
        file=files.get(rel,site/'pages'/rel)
        assert file.is_file() and digest(file)==key
        url=next((s['url'] for s in manifest['release'] if s['path']==rel),base+'/'+rel)
        assert url not in central
        with ZipFile(file) as z:
            central[url]=z.namelist()
        refs[url]=(file,key)
    assert len(central)==200
    return central,refs


def graph(work):
    site,mark=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    nav=qa.walk_site(root)
    # Only these three lessons added a link back to the environment instructions.
    pages={r['id']:r for r in catalog if r['kind']!='navigation'}
    keys={r['order']:r['id'] for r in pages.values() if r['kind']=='course'}
    scope=qa.prior.scope
    active=scope.links_for(root,pages)
    assert len(scope.walk([keys[101]],active,['main','prior','related']))==553
    assert sha256(json.dumps(active,sort_keys=True).encode()).hexdigest()==nav['sha256']
    for lesson in (406,409,412):
        active[keys[lesson]]['main'].remove(keys[402])
    assert sha256(json.dumps(active,sort_keys=True).encode()).hexdigest()==prior['graph']['navigation']['sha256']
    links=qa.prior.check_links(root,names)
    print(nav,links,flush=True)
    guide={}
    for name in ['labs','papers','models']:
        key='docs/zh-cn/'+name+'/index.md'
        older=subprocess.check_output(['git','show','7c5cb035e:'+key],cwd=ROOT).decode('utf8')
        current=(ROOT/key).read_text('utf8')
        targets=lambda text:Counter(re.findall(r'\]\(([^)]+)\)',text))
        assert not targets(older)-targets(current)
        guide[name]=dict(previous=targets(older).total(),now=targets(current).total())
    directory=qa.page_check.main_body(root/'zh-cn/labs/index.html').decode('utf8')
    anchors=re.findall(r'<a\b[^>]*?data-lab="\d+"[^>]*>',directory)
    assert len(anchors)==204,len(anchors)
    found={int(re.search('data-lab="([0-9]+)"',t)[1]):urls(t)[0] for t in anchors}
    assert found=={r['lab']:base+r['link'] for r in expected()}
    folders={int(p.name.split('-')[0]):p.name for p in (ROOT/'labs').iterdir()
             if p.is_dir() and re.match('^[0-9]+-',p.name)}
    assert found.keys()==folders.keys()
    central,refs=archives(site)
    verified=[]
    for entry in expected():
        n=entry['lab']
        if entry['fragment'] is None:
            continue
        page=root/(entry['link'].split('#')[0].lstrip('/')+'.html')
        article=qa.page_check.main_body(page).decode('utf8')
        title=re.findall(r'<h[2-4]\b[^>]*?\bid="'+re.escape(entry['fragment'])+'"(?: |>)',article)
        assert len(title)==1,(n,entry['fragment'])
        prefix='labs/'+folders[n]+'/'
        files=[]
        for url in set(urls(article))&central.keys():
            if any(('/'+prefix) in ('/'+s) for s in central[url]):
                files.append(refs[url][1])
            elif n==96 and url.endswith('/assistant-workbook.zip'):
                with ZipFile(refs[url][0]) as z:
                    wheel,=[p for p in z.namelist() if p.endswith('.whl')]
                    assert Path(wheel).name=='llm_study_assistant-0.1.0.dev1-py3-none-any.whl'
                    with ZipFile(BytesIO(z.read(wheel))) as w:
                        assert any(p.startswith('llm_study_assistant/') for p in w.namelist())
                files.append(refs[url][1])
        assert files,(n,prefix,urls(article)[:2])
        verified.append(dict(lab=n,hashes=sorted(files)))
    assert len(verified)==87
    result=dict(manifest=mark['manifest'],nav=nav,links=links,guides=guide,destinations=len(found),
                without_pager=553,new_environment_links=[406,409,412],
                verified=verified,archives=len(central),release=29)
    write(work/'graph.json',result)
    print(len(found),len(verified),guide)


def search(work):
    site,mark=locate(work)
    stage=site.parent
    for s in [HERE/'tool-queues-20261226-titles.mjs',HERE/'tool-queues-20261226.mjs',SELF.with_suffix('.mjs')]:
        subprocess.run(['node',s,stage],cwd=ROOT,check=True)
    names=['catalog-title-check.json','rebuilt-search.json','checked-queries.json']
    for name in names:
        shutil.copyfile(stage/name,work/name)
    headings,rebuilt,tests=[read(work/name) for name in names]
    assert not headings['exceptions'] and headings['pages']==560
    assert headings['entry']==rebuilt['entry']==tests['info']['index']
    assert headings['manifest']==rebuilt['manifest']==tests['info']['manifest']==mark['manifest']
    assert tests['queries']==758 and tests['targets']==92


def browser(work,cli):
    site,mark=locate(work)
    js=SELF.with_suffix('.js')
    spec=dict(base=f'http://127.0.0.1:{http.PORT}'+base+'/',out=work.as_posix(),rows=expected())
    driver=work/'visit.js'
    driver.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(spec)),'utf8')
    with http.serve(work,site/'pages'):
        observed=http.cli_run.exercise(str(cli),driver)
    assert not observed['errors'],observed['errors'][:4]
    assert len(observed['opened'])==24 and len(observed['pictures'])==12
    for img in observed['pictures']:
        img['sha256']=digest(work/img['file'])
    write(work/'browser.json',dict(program=digest(js),manifest=mark['manifest'],**observed))
    print(observed['cases'],flush=True)


def finish(work):
    site,mark=locate(work)
    graph,web,headings,rebuilt,tests=[read(work/name) for name in ['graph.json','browser.json',
                  'catalog-title-check.json','rebuilt-search.json','checked-queries.json']]
    assert web['program']==digest(SELF.with_suffix('.js'))
    assert tests['script']==digest(SELF.with_suffix('.mjs'))
    for v in (web,graph,headings,rebuilt,tests['info']):
        assert v['manifest']==mark['manifest']
    for img in web['pictures']:
        assert img['sha256']==digest(work/img['file'])
    for k,v in mark['logs'].items():
        assert digest(work/(k+'.log'))==v
    assert graph['destinations']==204 and len(graph['verified'])==87
    assert not headings['exceptions'] and len(tests['empty'])==3
    assert not web['errors'] and len(web['opened'])==24
    cpu=read(SELF.with_name(SELF.stem+'-cpu.json'))
    assert cpu['program']==digest(SELF.with_name(SELF.stem+'-cpu.py'))
    assert cpu['archive']==digest(site/'pages/labs/neural-networks/neural-networks-v1.zip')
    proof=dict(build=mark,program=digest(SELF),graph=graph,browser=web,headings=headings,
               search=tests,rebuilt=rebuilt,cpu=cpu['archive'],uploaded=False)
    write(work/'proof.json',proof)
    (work/'proof.json').replace(work/'verified.json')


def report(work):
    done=read(work/'closed.json')
    assert done['source']==PIN and done['sha256']==digest(work/'verified.json')
    assert not Path((work/'root.txt').read_text('utf8')).exists()
    proof=read(work/'verified.json')
    assert proof['program']==digest(SELF)
    write(SELF.with_suffix('.json'),proof)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    paths=[Path(s).resolve(strict=True) for s in sys.argv[2:]]
    {'graph':graph,'search':search,'browser':browser,'finish':finish,'report':report}[sys.argv[1]](*paths)
