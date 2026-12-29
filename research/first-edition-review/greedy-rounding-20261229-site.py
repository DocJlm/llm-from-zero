"""Two real chapter routes in a temporary VitePress build. No book ZIP extraction."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
base=import_module('ruler-preview-20261228')
http=base.http
THEME=ROOT/'docs/.vitepress/theme'
CPU=HERE/'greedy-rounding-20261229.json'
A='zh-cn/course/05-text-language/sampling'
B='zh-cn/course/14-evaluation-reliability/calibrating-confidence'
FILES=[SELF,JS,CPU,base.SELF,ROOT/'tests/greedy-rounding.test.mjs',ROOT/'docs/.vitepress/config.mjs',
       THEME/'index.js',THEME/'style.css',THEME/'branch-labs.css',THEME/'upstream.css',
       THEME/'components/GreedyRounding.vue',THEME/'utils/greedy-rounding.mjs',
       THEME/'components/SamplingLab.vue',THEME/'utils/sampling.mjs',THEME/'components/CalibrationThresholdLab.vue',
       ROOT/('docs/'+A+'.md'),ROOT/('docs/'+B+'.md')]
ENTRY=base.ENTRY.split('import ModeBoundaryLab')[0]+"""
import { defineAsyncComponent } from 'vue'
export default {extends:DefaultTheme, enhanceApp({app}){
  app.component('SamplingLab', defineAsyncComponent(()=>import('../../../docs/.vitepress/theme/components/SamplingLab.vue')))
}}
"""
CONFIG=base.CONFIG.replace('平均值复核','贪心选择与温度').replace('vite:{build:',
    'vite:{define:{__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:true},build:')


def snapshot():
    return {p.relative_to(ROOT).as_posix():digest(p) for p in FILES}


def verify(work,cli):
    before=snapshot()
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(CONFIG,'utf8')
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    for name in (A,B):
        dst=work/(name+'.md')
        dst.parent.mkdir(parents=True)
        raw=(ROOT/'docs'/(name+'.md')).read_text('utf8')
        assert raw.count('../../../.vitepress/theme/')==1
        dst.write_text(raw.replace('../../../.vitepress/theme/','../../../../docs/.vitepress/theme/'),'utf8')
        if name==B:
            code=raw.split('{#calibration-rounding}')[1].split('```python\n')[1].split('```')[0]
            sample=subprocess.check_output([sys.executable,'-I','-S','-B','-c',code],cwd=ROOT).decode().splitlines()
            assert sample==['1 [0.499755859375, 0.5] 1','4 [0.5, 0.5] 0']
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                         cwd=ROOT,capture_output=True,timeout=240)
    if build.returncode:
        raise RuntimeError((build.stdout+build.stderr).decode('utf8','replace')[-1400:])
    folder=work/'.vitepress/dist'
    for name,anchor in [(A,'greedy-rounding'),(B,'calibration-rounding')]:
        html=(folder/(name+'.html')).read_text('utf8')
        assert html.count('id="'+anchor+'"')==1 and 'katex-html' in html and 'katex-error' not in html
    out=work/'output/playwright'
    out.mkdir(parents=True)
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=out.as_posix(),rows=read(CPU)['rows'])
    program=work/'exercise.js'
    program.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with http.serve(work,folder):
        hits=http.cli_run.exercise(str(cli),program)
    assert not hits['errors'],hits['errors'][:3]
    assert hits['visits']==[320,390,768,1280]
    rows=hits['checks']
    expected={(w,px,x['higher'],x['temperature'],x['bits'],*x['saved'],x['scoreID'],x['savedID'])
              for w in hits['visits'] for px in [17,22] for x in config['rows']}
    assert len(rows)==96 and {tuple(r[:9]) for r in rows if max(r[10:])<=1}==expected
    assert min(r[9] for r in rows if r[1]==22)>max(r[9] for r in rows if r[1]==17)
    screens={f:digest(out/f) for f in hits['screens']}
    assert len(screens)==8 and before==snapshot()
    print(len(rows),sample,len(screens),flush=True)
    if '--hold' in sys.argv:
        print(out.as_posix(),flush=True)
        for _ in range(240):
            if (work/'done').exists():break
            time.sleep(1)
    return dict(inputs=before,screens=screens,cases=rows,roundTrips=hits['visits'],errors=hits['errors'],
                sample=sample,fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='rounding-',dir=ROOT) as name:
        print(name,flush=True)
        checks=verify(Path(name),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(name).exists()
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),dict(**checks,released=True))
