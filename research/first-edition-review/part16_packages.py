"""Verify lessons that use several archives and sparse public assets.
Uses the renderer, browser harness and ledger checks from the single-package reviews.
"""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import subprocess, sys, time, re, json
import part10_preview as renderer
from part10_preview import base, http, CONFIG, ENTRY, THEME
from part10_audit import BASE, HERE, sha
from part17_reader_zip import ROOT, digest, read, write

SELF=Path(__file__).resolve()


from part16_public import public_files


def exercise(work,cli,source,orders,widgets,extra,states,screens):
    js=source.with_suffix('.js')
    receipt=source.with_name(source.name.replace('-site.py','-labs.json'))
    lab=read(receipt)
    packages={r['path'].removeprefix('docs/public/'):r for r in lab['archives']}
    assert len(packages)==len(lab['archives'])
    slugs={r['order']:'zh-cn/'+r['slug'] for r in read(THEME/'data/catalog.json')
           if r['kind']=='course' and r['order'] in orders}
    assert set(slugs)==set(orders)
    def snapshot():
        files=[SELF,renderer.SELF,source,js,receipt,base.SELF,THEME.parent/'config.mjs',THEME.parent/'zip-sizes.json',
               ROOT/'docs/public/labs/archive-checksums.txt',
               *[THEME/name for name in ('upstream.css','style.css','branch-labs.css')],
               *[ROOT/'docs'/(slug+'.md') for slug in slugs.values()],*[ROOT/k for k in extra]]
        return {p.relative_to(ROOT).as_posix():digest(p) for p in files}
    before=snapshot()
    assert all(before[k]==v for k,v in lab['pages'].items())
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(CONFIG,'utf8')
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    for rel,meta in packages.items():
        out=work/'public'/rel
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(subprocess.check_output(['git','show','HEAD:docs/public/'+rel],cwd=ROOT))
        assert digest(out)==meta['sha256']
    for key,b in public_files(lab['pin'],lab['assets']):
        assert sha(b)==lab['assets'][key]
        target=work/'public'/key.removeprefix('docs/public/')
        assert target.resolve().is_relative_to((work/'public').resolve()) and not target.exists()
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(b)
    for slug in slugs.values():
        dst=work/(slug+'.md')
        dst.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        dst.write_text(raw.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                         cwd=ROOT,capture_output=True,timeout=240)
    if build.returncode:
        raise RuntimeError((build.stdout+build.stderr).decode('utf8','replace')[:1450])
    folder=work/'.vitepress/dist'
    for number,slug in slugs.items():
        html=(folder/(slug+'.html')).read_text('utf8')
        assert 'katex-error' not in html and 'katex-html' in html and '<h1' in html,slug
        for pattern in set(widgets.values()):
            assert html.count('class="'+pattern+'"')==int(widgets.get(number)==pattern)
    for rel,meta in packages.items():
        assert digest(folder/rel)==meta['sha256']
    out=work/'output/playwright'
    out.mkdir(parents=True)
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',slugs=slugs,folder=out.as_posix(),cases=dict(packages=packages,variants=lab['cases'],scores=lab.get('scores')))
    program=work/'exercise.js'
    program.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    assert all(digest(folder/k.removeprefix('docs/public/'))==h for k,h in lab['assets'].items())
    with http.serve(work,folder):
        hits=http.cli_run.exercise(str(cli),program)
    assert not hits['errors'],hits['errors'][:3]
    visits=hits['visits']
    assert len(visits)==4*len(orders) and {(w,n,k) for w,n,k,x in visits if x<=1}=={
        (w,n,k) for w in [320,1280] for n in [17,22] for k in slugs}
    assert len(hits['states'])==states
    for width in (320,1280):
        paths=[name for w,k,name,n,sha in hits['links'] if w==width and n==packages[name]['bytes'] and sha==packages[name]['sha256']]
        expected=[]
        for slug in slugs.values():
            page=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
            expected.extend(k for k in packages for _ in range(page.count('(/'+k+')')))
        assert sorted(paths)==sorted(expected) and set(paths)==set(packages),paths
    assert before==snapshot()
    assert len(list(out.glob('*.png')))==screens
    if '--hold' in sys.argv:
        print(out.as_posix(),flush=True)
        for _ in range(300):
            if (work/'done').exists():break
            time.sleep(1)
    return dict(inputs=before,**hits,fixtureOnly=True,uploaded=False)


def preview(source,orders,widgets,extra,states,screens):
    if not __debug__: raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='study10-',dir=ROOT) as name:
        checks=exercise(Path(name),Path(sys.argv[1]).resolve(strict=True),source,orders,widgets,extra,states,screens)
    assert not Path(name).exists()
    print(len(checks['visits']),len(checks['states']),len(checks['links']),'released')
    if '--record' in sys.argv:
        assert not source.with_suffix('.json').exists()
        write(source.with_suffix('.json'),dict(**checks,released=True))


def verify(source,rev,orders,tests,checks):
    stem=source.name.removesuffix('-check.py')
    ledger=(HERE/(stem+'.md')).read_text('utf8')
    assert rev in ledger
    table=[]
    for line in ledger.splitlines():
        if line.startswith('| ['):
            item,goal,task,answer=line[2:-2].split(' | ')
            assert len(task)>=9 and len(answer)>=18
            table.append((item,goal))
    for target in re.findall(r'\]\(([^)]+)\)',ledger):
        assert target.startswith('https://') or (HERE/target).is_file(),target
    base='research/first-edition-review/'+stem
    lab,site=[json.loads((ROOT/(base+'-'+kind+'.json')).read_bytes()) for kind in ['labs','site']]
    assert site['released'] and site['fixtureOnly'] and not site['errors'] and not site['uploaded']
    known=lab['archives']
    assert known and len({item['path'] for item in known})==len(known)
    names=set(site['inputs']) | set(lab['pages']) | {v['path'] for v in known} | set(lab['assets']) | set(tests)
    names.update(base+s for s in ('-labs.py','-labs.json','-site.py','-site.js','-site.json'))
    with patch.object(BASE,'REVISION',rev):
        files=dict(BASE.frozen_files(names))
    assert lab['driver']==sha(files[base+'-labs.py'])
    for group in [lab['pages'],site['inputs']]:
        assert all(sha(files[k])==v for k,v in group.items())
    for obj in known:
        raw=files[obj['path']]
        assert sha(raw)==obj['sha256'] and len(raw)==obj['bytes']
        with ZipFile(BytesIO(raw)) as z:
            assert len(set(z.namelist()))==len(z.namelist())==obj['entries']
            assert z.testzip() is None
    assert all(sha(files[k])==v for k,v in lab['assets'].items())
    checks(lab,site,known,files)
    articles={r['order']:r for r in json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
              if r['kind']=='course' and r['order'] in orders}
    goals=[]
    for i in orders:
        entry=articles[i]
        path='docs/zh-cn/'+entry['slug']+'.md'
        assert path in lab['pages'] and path in site['inputs']
        # Normalize line endings only for parsing. The byte hashes above remain exact.
        content=files[path].decode().replace('\r\n','\n')
        header=re.split(r'\n\S',content.split('goals:\n',1)[1],maxsplit=1)[0].splitlines()
        assert header==['  - '+goal for goal in entry['goals']]
        goals.extend((f'[{i}.{j}](../../{path})',goal) for j,goal in enumerate(entry['goals'],1))
    assert goals==table and len(articles)==len(lab['pages'])==len(orders)
    assert len(site['visits'])==4*len(orders)
    expected=[]
    for width in (320,1280):
        for key in orders:
            page=files['docs/zh-cn/'+articles[key]['slug']+'.md'].decode()
            for obj in known:
                path=obj['path'].removeprefix('docs/public/')
                expected.extend([[width,key,path,obj['bytes'],obj['sha256']]]*page.count('(/'+path+')'))
        for size in (17,22):
            assert sorted(k for w,p,k,d in site['visits'] if w==width and p==size and d<=1)==orders
    assert expected and sorted(expected)==sorted(site['links'])
    assert set(t[2] for t in expected)=={item['path'].removeprefix('docs/public/') for item in known}
    if '--node' in sys.argv:
        subprocess.run(['node','--test','--test-reporter=tap','--test-concurrency=2',*tests],cwd=ROOT,check=True)
    print(orders,len(goals),'goals',len(site['visits']),'views',len(site['states']),'states',len(site['links']),'downloads')
