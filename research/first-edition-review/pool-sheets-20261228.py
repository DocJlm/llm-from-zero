"""Temporary VitePress article fixture using existing theme styles. No audio assets or model."""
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
ruler=import_module('ruler-preview-20261228')
http=ruler.http
ARTICLE=ROOT/'docs/zh-cn/papers/glmv.md'
THEME=ROOT/'docs/.vitepress/theme'
FILES=[ARTICLE,JS,ruler.SELF,THEME/'components/GlmvCurriculumLab.vue',THEME/'utils/glmv-curriculum.mjs',
       THEME/'style.css',THEME/'branch-labs.css',THEME/'upstream.css',ROOT/'tests/glmv-curriculum.test.mjs']


def review(work,cli,hold):
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    (work/'.vitepress/config.mjs').write_text(ruler.CONFIG.replace('平均值复核','题单和采样预算'),'utf8')
    entry=ruler.ENTRY.split('import ModeBoundaryLab')[0]+"""import Glmv from '../../../docs/.vitepress/theme/components/GlmvCurriculumLab.vue'
export default { extends: DefaultTheme, enhanceApp({app}){ app.component('GlmvCurriculumLab',Glmv) } }
"""
    (work/'.vitepress/theme/index.js').write_text(entry,'utf8')
    text=ARTICLE.read_text('utf8').replace('../../.vitepress/theme/components/','../docs/.vitepress/theme/components/')
    (work/'index.md').write_text(text,'utf8')
    p=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],cwd=ROOT,timeout=200,capture_output=True)
    if p.returncode:raise RuntimeError((p.stderr+p.stdout).decode('utf8','replace')[:810])
    folder=work/'.vitepress/dist'
    html=(folder/'index.html').read_text('utf8')
    assert html.count('id="two-pools"')==1 and 'glmv-lab' in html
    assert '预计对错各半的组数' in html and '<audio' not in html
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix())
    script=work/'pool.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,folder):visits=http.cli_run.exercise(str(cli),script)
    assert not visits['errors'] and len(visits['sizes'])==8 and len(visits['cases'])==24,visits['errors']
    shots={name:digest(work/name) for name in visits['pictures']}
    assert len(shots)==2
    print(work.name,shots,flush=True)
    if hold:
        until=time.monotonic()+480
        while not (work/'release').is_file():
            if time.monotonic()>until:raise TimeoutError('image review')
            time.sleep(2)
    return dict(program=digest(SELF),fixtureOnly=True,uploaded=False,screens=shots,visits=visits,
                cli=subprocess.check_output(['node',str(cli),'--version']).decode().strip(),
                files={p.relative_to(ROOT).as_posix():digest(p) for p in FILES})


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='pool-preview-',dir=ROOT) as name:
        print(Path(name).name,flush=True)
        result=review(Path(name),Path(sys.argv[1]).resolve(strict=True),'--hold' in sys.argv)
    assert not Path(name).exists()
    out=SELF.with_suffix('.json')
    if out.exists():print('existing result kept')
    else:write(out,dict(released=True,**result))
