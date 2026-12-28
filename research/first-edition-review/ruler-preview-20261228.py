"""Build a local single-page VitePress fixture with the book styles, no archive expansion."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import time
import subprocess

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
http=import_module('visual-scoring-site-20261228').http
PAPER=ROOT/'docs/zh-cn/papers/hunyuan-a13b.md'
THEME=ROOT/'docs/.vitepress/theme'
SOURCES=[PAPER,THEME/'components/RulerAverages.vue',THEME/'utils/ruler-averages.mjs',ROOT/'tests/ruler-averages.test.mjs',
         THEME/'upstream.css',THEME/'style.css',THEME/'branch-labs.css']
CONFIG="""import { defineConfig } from 'vitepress'
import book from '../../docs/.vitepress/config.mjs'
export default defineConfig({
  title:'平均值复核',base:'/llm-from-zero/',lang:'zh-CN',cleanUrls:true,ignoreDeadLinks:true,
  head:[['link',{rel:'icon',type:'image/svg+xml',href:'/llm-from-zero/favicon.svg'}]],
  markdown:book.markdown,themeConfig:{sidebar:false,outline:false},vite:{build:{minify:false}}
})
"""
ENTRY="""import DefaultTheme from 'vitepress/theme'
import 'katex/dist/katex.min.css'
import '../../../docs/.vitepress/theme/upstream.css'
import '../../../docs/.vitepress/theme/style.css'
import '../../../docs/.vitepress/theme/branch-labs.css'
import ModeBoundaryLab from '../../../docs/.vitepress/theme/components/ModeBoundaryLab.vue'
import HeadGeometryLab from '../../../docs/.vitepress/theme/components/HeadGeometryLab.vue'
export default {extends:DefaultTheme,enhanceApp({app}) {
  app.component('ModeBoundaryLab',ModeBoundaryLab)
  app.component('HeadGeometryLab',HeadGeometryLab)
}}
"""


def exercise(work,cli,hold):
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/config.mjs').write_text(CONFIG,'utf8')
    (work/'.vitepress/theme/index.js').write_text(ENTRY,'utf8')
    source=PAPER.read_text('utf8').replace('../../.vitepress/theme/components/RulerAverages.vue',
                                           '../docs/.vitepress/theme/components/RulerAverages.vue')
    (work/'index.md').write_text(source,'utf8')
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                         cwd=ROOT,capture_output=True,timeout=240)
    if build.returncode:raise RuntimeError((build.stderr+build.stdout).decode('utf8','replace')[:1200])
    folder=work/'.vitepress/dist'
    html=(folder/'index.html').read_text('utf8')
    assert html.count('id="length-weights"')==1 and 'ruler-averages' in html and 'katex-error' not in html
    assert 'katex-html' in html and '76.5' in html
    table=read(HERE/'length-averages-20261228.json')['table6']
    raw=subprocess.check_output(['node','--input-type=module','-e',
        "import {rows} from './docs/.vitepress/theme/utils/ruler-averages.mjs';console.log(JSON.stringify(rows))"],cwd=ROOT)
    assert json.loads(raw)==table['rows']
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),rows=table['rows'])
    script=work/'ruler.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,folder):visits=http.cli_run.exercise(str(cli),script)
    assert not visits['errors'] and len(visits['cases'])==22 and len(visits['sizes'])==8 and len(visits['screens'])==2,visits['errors']
    screens={name:digest(work/name) for name in visits['screens']}
    print('checked',work.name,screens,flush=True)
    if hold:
        due=time.monotonic()+600
        while not (work/'release').exists():
            if time.monotonic()>due:raise TimeoutError('review took too long')
            time.sleep(2)
    return dict(program=digest(SELF),probe=digest(JS),screens=screens,visits=visits,fixtureOnly=True,uploaded=False,
                cli=subprocess.check_output(['node',str(cli),'--version']).decode().strip(),
                files={f.relative_to(ROOT).as_posix():digest(f) for f in SOURCES})


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='ruler-preview-',dir=ROOT) as name:
        print(Path(name).name,flush=True)
        result=exercise(Path(name).resolve(),Path(sys.argv[1]).resolve(strict=True),'--hold' in sys.argv)
    assert not Path(name).exists()
    out=SELF.with_suffix('.json')
    if out.exists():print('existing record preserved')
    else:write(out,dict(released=True,**result))
