"""Isolated VitePress previews using the book renderer, real styles, and the reader ZIP."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time
from part17_reader_zip import ROOT, digest, read, write

SELF=Path(__file__).resolve()
base=import_module('ruler-preview-20261228')
http=base.http
THEME=ROOT/'docs/.vitepress/theme'
ENTRY=base.ENTRY.split('import ModeBoundaryLab')[0]+"export default {extends: DefaultTheme}\n"
CONFIG=base.CONFIG.replace('平均值复核','第十编').replace('vite:{build:',
    'vite:{define:{__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:true},build:')


def verify(work,cli,source,orders,widgets,extra,states,screens):
    js=source.with_suffix('.js')
    receipt=source.with_name(source.name.replace('-site.py','-labs.json'))
    lab=read(receipt)
    packages={lab['archive']['path'].removeprefix('docs/public/'):lab['archive']}
    if lab.get('extra'):
        packages[lab['extra']['path'].removeprefix('docs/public/')]=lab['extra']
    slugs={r['order']:'zh-cn/'+r['slug'] for r in read(THEME/'data/catalog.json')
           if r['kind']=='course' and r['order'] in orders}
    assert set(slugs)==set(orders)
    def snapshot():
        files=[SELF,source,js,receipt,base.SELF,THEME.parent/'config.mjs',THEME.parent/'zip-sizes.json',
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
    for slug in slugs.values():
        dst=work/(slug+'.md')
        dst.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        dst.write_text(raw.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                         cwd=ROOT,capture_output=True,timeout=240)
    if build.returncode:
        raise RuntimeError((build.stdout+build.stderr).decode('utf8','replace')[-1600:])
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
        checks=verify(Path(name),Path(sys.argv[1]).resolve(strict=True),source,orders,widgets,extra,states,screens)
    assert not Path(name).exists()
    print(len(checks['visits']),len(checks['states']),len(checks['links']),'released')
    if '--record' in sys.argv:
        assert not source.with_suffix('.json').exists()
        write(source.with_suffix('.json'),dict(**checks,released=True))
