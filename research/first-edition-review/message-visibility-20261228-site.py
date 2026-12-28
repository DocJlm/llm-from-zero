"""Build the two complete lessons with the book markdown plugins. Use the local Playwright CLI."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
ruler=import_module('ruler-preview-20261228')
http=ruler.http
source=HERE/'message-visibility-20261228.json'
pages={'service':ROOT/'docs/zh-cn/course/13-inference-deployment/model-service.md','memory':ROOT/'docs/zh-cn/course/15-applications/task-state-and-memory.md'}
vue=ROOT/'docs/.vitepress/theme/components/MessageVisibility.vue'
entry=ruler.ENTRY.split('import ModeBoundaryLab')[0]+"""
import { defineAsyncComponent } from 'vue'
export default {extends:DefaultTheme, enhanceApp({app}){
  app.component('MermaidDiagram', defineAsyncComponent(()=>import('../../../docs/.vitepress/theme/components/MermaidDiagram.vue')))
}}
"""
config=ruler.CONFIG.replace('平均值复核','课文与实验对照').replace('vite:{build:',
    'vite:{define:{__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:true},build:')


def test(work,cli):
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(entry,'utf8')
    (work/'.vitepress/config.mjs').write_text(config,'utf8')
    for name,path in pages.items():
        page=path.read_text('utf8').replace('../../../.vitepress/theme/','../docs/.vitepress/theme/')
        (work/(name+'.md')).write_text(page,'utf8')
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                          cwd=ROOT,capture_output=True,timeout=220)
    if result.returncode:
        raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-1600:])
    site=work/'.vitepress/dist'
    html=(site/'memory.html').read_text('utf8')
    assert 'id="screen-and-messages"' in html and 'message-proof' in html
    out=work/'output/playwright'
    out.mkdir(parents=True)
    cfg=dict(folder=out.as_posix(),base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',runs=read(source)['runs'])
    script=work/'check.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(work,site):
        visits=http.cli_run.exercise(str(cli),script)
    assert not visits['errors'] and len(visits['cases'])==48 and len(visits['screens'])==4, visits['errors']
    results=visits['cases']
    assert len({(e['width'],e['px'],e['mode'],e['note'],e['hidden']) for e in results})==48
    sizes={px:{e['font'] for e in results if e['px']==px} for px in [17,22]}
    assert min(sizes[22])>max(sizes[17]),sizes
    screens={name:digest(out/(name+'.png')) for name in visits['screens']}
    files=[SELF,JS,vue,source,*pages.values(),ROOT/'docs/.vitepress/config.mjs',ROOT/'docs/.vitepress/theme/style.css',
           ROOT/'docs/.vitepress/theme/components/MermaidDiagram.vue',ROOT/'docs/.vitepress/theme/utils/mermaidRenderer.js']
    print(len(results),sizes,max(e['overflow'] for e in results),list(screens))
    if '--hold' in sys.argv:
        print(out.as_posix(),flush=True)
        for _ in range(150):
            if (work/'done').exists():
                break
            time.sleep(1)
    return dict(inputs={p.relative_to(ROOT).as_posix():digest(p) for p in files},
                screenshots=screens,checks=results,errors=visits['errors'],fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    with TemporaryDirectory(prefix='visibility-',dir=ROOT) as directory:
        print(directory,flush=True)
        results=test(Path(directory),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(directory).exists()
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),dict(released=True,**results))
