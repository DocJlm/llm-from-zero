"""Local site QA. Run graph, search and browser, then finish on the same temporary-pages.py folder."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='0bb24fdfa4bff47af47412605d328404c6fbef4a'
lab=import_module('lab-directory-20261226')
survey=import_module('reader-link-review')
qa=lab.qa
http=qa.page_check.http
targets={'resources/index':['check-lab-zip','material-evidence','lab-package-revisions','recorded-paths']}
probe=import_module('media-lookup-20261227-browser')
from collections import Counter
from hashlib import sha256
from urllib.parse import quote
from urllib.request import build_opener,ProxyHandler
from zipfile import ZipFile


def locate(work):
    site,=work.glob('pages-*')
    record=read(work/'build.json')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(HERE/'temporary-pages.py')
    assert record['manifest']==digest(site/'manifest.json')
    assert record['tests']==779 and record['publishing']==28
    return site,record


def graph(work):
    site,record=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    items={p['id']:p for p in lab.catalog}
    assert len(items)==560 and nav['from_first']==553
    panels=survey.panels(root,items)
    for page,marks in targets.items():
        article=(root/'zh-cn'/(page+'.html')).read_text('utf8')
        assert all(article.count('id="'+k+'"')==1 for k in marks) and 'katex-error' not in article
    central,refs=lab.archives(site)
    assert len(central)==len(refs)==200
    rows=read(probe.PACKS)
    assets=sorted(p.relative_to(probe.PUBLIC).as_posix() for p in probe.PUBLIC.rglob('*')
                  if p.suffix.lower() in probe.FORMATS and p.is_file())
    assert rows['files']==len(assets)
    groups={}
    inventory=sha256()
    for name in assets:
        body=(root/name).read_bytes()
        assert body==(probe.PUBLIC/name).read_bytes(),name
        key=sha256(body).hexdigest()
        inventory.update(f'{name}\t{len(body)}\t{key}\n'.encode())
        groups.setdefault(key,[]).append(name)
    assert len(groups)==rows['distinct'] and inventory.hexdigest()==rows['inventory']
    packed={}
    count=0
    for file,h in refs.values():
        with ZipFile(file) as z:
            for item in z.infolist():
                if item.is_dir() or Path(item.filename).suffix.lower() not in probe.FORMATS:continue
                raw=z.read(item)
                key=sha256(raw).hexdigest()
                if key in groups:
                    assert raw==(root/groups[key][0]).read_bytes()
                    packed.setdefault(h,set()).add(key)
                    count+=1
    assert rows['archives']=={h:sorted(keys) for h,keys in packed.items()} and count==974
    guide='zh-cn/resources/'
    for name,anchor in [('image-resolution-and-documents','material-evidence'),('audio-inputs','material-evidence'),
                        ('speech-generation-dialogue','check-lab-zip')]:
        body=(root/'zh-cn/course/16-multimodal'/(name+'.html')).read_text('utf8')
        assert '/llm-from-zero/'+guide+'#'+anchor in lab.urls(body)
    write(work/'graph.json',dict(manifest=record['manifest'],links=links,nav=nav,panels=panels,
          archives=len(refs),inventory=rows['inventory'],assets=len(assets),distinct=len(groups),
          duplicates=sum(len(items)>1 for items in groups.values()),members=count,linked=len(packed)))
    print(links,len(assets),len(groups),count,flush=True)


def search(work):
    _,record=locate(work)
    for script in ('tool-queues-20261226-titles.mjs','tool-queues-20261226.mjs','lab-directory-20261226.mjs',SELF.with_suffix('.mjs').name):
        subprocess.run(['node',HERE/script,work],cwd=ROOT,check=True)
    titles,rebuilt,queries,sections=[read(work/(k+'.json')) for k in ('catalog-title-check','rebuilt-search','checked-queries','sections')]
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert titles['entry']==rebuilt['entry']==queries['info']['index']==sections['index']
    assert queries['first']==queries['targets']==92 and len(queries['empty'])==3
    assert all(v['manifest']==record['manifest'] for v in (titles,rebuilt,queries['info'],sections))
    assert not queries['changed'],queries['changed']
    assert len(sections['rows'])==3 and sections['script']==digest(SELF.with_suffix('.mjs'))
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,
                                  queries=queries,sections=sections))


def browser(work,cli):
    site,record=locate(work)
    root=site/'pages'
    origin=f'http://127.0.0.1:{http.PORT}/llm-from-zero/'
    paths=sorted(p.relative_to(probe.PUBLIC).as_posix() for p in probe.PUBLIC.rglob('*')
                 if p.suffix.lower() in probe.FORMATS and p.is_file())
    notes=['labs/'+x for x in ['104-audio/ORIGIN.md','114-evidence/ORIGIN.txt',
           'clock-asr-samples/SOURCE-LICENSE.txt','clock-asr-samples/CREDITS.txt',
           'video-selection/CREDITS.txt','generated-speech/CREDITS.txt']]
    direct=build_opener(ProxyHandler({}))
    types=Counter()
    inventory=sha256()
    with http.serve(work,root):
        probe.run(work,cli,origin)
        result=read(work/'media-check.json')
        assert not result['errors']
        for name in paths+notes:
            url=origin+quote(name,safe='/')
            with direct.open(url,timeout=20) as response:
                assert response.status==200 and response.geturl()==url
                raw=response.read()
                types[response.headers.get_content_type()]+=1
                assert raw==(root/name).read_bytes()==(probe.PUBLIC/name).read_bytes(),name
                inventory.update(f'{name}\t{len(raw)}\t{sha256(raw).hexdigest()}\n'.encode())
    result.update(manifest=record['manifest'],requests=len(paths)+len(notes),credits=notes,
                  responseDigest=inventory.hexdigest(),mimes=dict(types))
    write(work/'browser.json',result)
    print(result['requests'],types,flush=True)


def finish(work):
    _,record=locate(work)
    result=dict(build=record,program=digest(SELF),uploaded=False)
    for name in ('graph','search','browser'):
        row=read(work/(name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    for name,row in record['logs'].items():
        assert digest(work/(name+'.log'))==row['log']
    assert result['browser']['driver']==digest(probe.SELF)
    assert result['browser']['browser']==digest(probe.PROGRAM)
    assert result['search']['sections']['script']==digest(SELF.with_suffix('.mjs'))
    for pic in result['browser']['pictures']:
        assert digest(work/pic['file'])==pic['sha256']
    source=read(HERE/'media-lookup-20261227-materials.json')
    assert source['script']==digest(HERE/'media-lookup-20261227-materials.py')
    assert source['mapping']==result['browser']['index']==digest(probe.PACKS)
    plan=read(ROOT/'scripts/pages-downloads.json')
    release={r['sha256'] for r in plan['release']}
    packed=set(read(probe.PACKS)['archives'])
    assert len(release)==len(packed)==29 and len(release&packed)==15
    result['archives']=dict(release=len(release),withMaterial=len(packed),both=len(release&packed),
                            plan=digest(ROOT/'scripts/pages-downloads.json'))
    resources=next(work.glob('pages-*'))/'pages/assets'
    chunks={f.name:dict(bytes=f.stat().st_size,sha256=digest(f)) for f in resources.glob('zh-cn_resources_index.md.*.js')}
    assert len(chunks)==2 and any(k.endswith('.lean.js') for k in chunks)
    result['resourceScripts']=chunks
    result['materialsProof']=digest(HERE/'media-lookup-20261227-materials.json')
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in sys.argv[2:]]
    {'browser':browser,'graph':graph,'search':search,'finish':finish}[sys.argv[1]](*paths)
