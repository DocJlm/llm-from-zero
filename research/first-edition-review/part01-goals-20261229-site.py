"""Exercise the eight introductory chapters in a temporary VitePress site."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time
from part17_reader_zip import ROOT, digest, read, write

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
base=import_module('ruler-preview-20261228')
http=base.http
THEME=ROOT/'docs/.vitepress/theme'
TOKENS=THEME/'data/token-examples.json'
IMAGE='images/foundations/training-and-inference-v1.png'
CATALOG=read(THEME/'data/catalog.json')
SLUGS={r['order']:'zh-cn/'+r['slug'] for r in CATALOG if r['kind']=='course' and 101<=r['order']<=108}
GLOBAL=['OneParameterLab','TokenExplorer','AssistantRequestWalkthrough']
WIDGETS=GLOBAL+['PrefixChoiceLab','HandbookContext','RateComparison']
ENTRY=base.ENTRY.split('import ModeBoundaryLab')[0]+"""
import { defineAsyncComponent } from 'vue'
export default {extends:DefaultTheme, enhanceApp({app}){
"""+''.join("app.component('%s',defineAsyncComponent(()=>import('../../../docs/.vitepress/theme/components/%s.vue')))\n"%(w,w)
             for w in GLOBAL)+"}}"
CONFIG=base.CONFIG.replace('平均值复核','第一编').replace('vite:{build:',
    'vite:{define:{__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:true},build:')


def snapshot():
    files=[SELF,JS,TOKENS,base.SELF,ROOT/'docs/public'/IMAGE,ROOT/'docs/.vitepress/config.mjs',
           ROOT/'docs/public/data/pythia-checkpoint-observer.json',ROOT/'tests/prefix-choice.test.mjs',
           *[THEME/name for name in ['upstream.css','style.css','branch-labs.css']],
           *[THEME/'components'/(s+'.vue') for s in WIDGETS],
           *[THEME/'utils'/(s+'.mjs') for s in ['prefix-choice','one-parameter','handbook-context']],
           *[ROOT/'docs'/(slug+'.md') for slug in SLUGS.values()]]
    return {p.relative_to(ROOT).as_posix():digest(p) for p in files}


def verify(work,cli):
    before=snapshot()
    assert sorted(SLUGS)==list(range(101,109))
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(CONFIG,'utf8')
    for name in ['favicon.svg',IMAGE]:
        dst=work/'public'/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((ROOT/'docs/public'/name).read_bytes())
    for slug in SLUGS.values():
        dst=work/(slug+'.md')
        dst.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        dst.write_text(raw.replace('../../../.vitepress/theme/','../../../../docs/.vitepress/theme/'),'utf8')
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                         cwd=ROOT,capture_output=True,timeout=240)
    if build.returncode:
        raise RuntimeError((build.stdout+build.stderr).decode('utf8','replace')[-1800:])
    folder=work/'.vitepress/dist'
    for slug in SLUGS.values():
        html=(folder/(slug+'.html')).read_text('utf8')
        assert 'katex-error' not in html and '<h1' in html,slug
    out=work/'output/playwright'
    out.mkdir(parents=True)
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=out.as_posix(),slugs=SLUGS,tokens=read(TOKENS)['examples'])
    program=work/'exercise.js'
    program.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with http.serve(work,folder):
        hits=http.cli_run.exercise(str(cli),program)
    assert not hits['errors'],hits['errors'][:4]
    visits=hits['visits']
    assert len(visits)==32 and {(w,k,n) for w,k,n,x in visits if x<=1}=={
        (w,k,n) for w in [320,1280] for k in SLUGS for n in [17,22]}
    rows=hits['checks']
    assert len(rows)==24
    assert min(r[4] for r in rows if r[1]==22)>max(r[4] for r in rows if r[1]==17),rows[:8]
    screens={f:digest(out/f) for f in hits['screens']}
    assert len(screens)==4 and before==snapshot()
    print(len(visits),len(rows),len(screens),flush=True)
    if '--hold' in sys.argv:
        print(out.as_posix(),flush=True)
        for _ in range(240):
            if (work/'done').exists():break
            time.sleep(1)
    return dict(inputs=before,screens=screens,cases=rows,visits=visits,errors=hits['errors'],fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='prefix-',dir=ROOT) as name:
        print(name,flush=True)
        checks=verify(Path(name),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(name).exists()
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),dict(**checks,released=True))
