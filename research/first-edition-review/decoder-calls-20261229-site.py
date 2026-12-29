"""Render the two decoder pages in isolation and check the jump in both directions."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
experiment=HERE/'decoder-calls-20261229.json'
layout=import_module('ruler-preview-20261228')
http=layout.http
paths={'zh-cn/course/06-transformer/residual-normalization-ffn':'variance-divisor',
       'zh-cn/course/06-transformer/decoder-block':'count-dropout-calls'}


def run(work,cli):
    inputs=read(experiment)['inputs']
    for name,sha in inputs.items():
        assert digest(ROOT/name)==sha
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    entry=layout.ENTRY.split('import ModeBoundaryLab')[0]+'export default {extends:DefaultTheme}\n'
    (work/'.vitepress/theme/index.js').write_text(entry,'utf8')
    (work/'.vitepress/config.mjs').write_text(layout.CONFIG.replace('平均值复核','核对方差和丢弃位置'),'utf8')
    for key in paths:
        target=work/(key+'.md')
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((ROOT/'docs'/(key+'.md')).read_bytes())
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                          cwd=ROOT,capture_output=True,timeout=220)
    if result.returncode:
        raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-1400:])
    site=work/'.vitepress/dist'
    for key,anchor in paths.items():
        html=(site/(key+'.html')).read_text('utf8')
        assert html.count('id="'+anchor+'"')==1 and 'katex-error' not in html and 'katex-html' in html
    first,second=[path+'#'+slug for path,slug in paths.items()]
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',first=first,second=second)
    script=work/'exam.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
    with http.serve(work,site):
        visits=http.cli_run.exercise(str(cli),script)
    assert not visits['errors'],visits['errors'][:4]
    assert len(visits['tests'])==16
    assert {(t['width'],t['px'],t['anchor']) for t in visits['tests']}=={
        (w,px,'#'+anchor) for w in [320,390,768,1280] for px in [17,22] for anchor in paths.values()}
    return dict(**visits,inputs=inputs,source=digest(experiment),program=digest(SELF),probe=digest(JS),
                layout=digest(layout.SELF),fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='calls-',dir=ROOT) as directory:
        results=run(Path(directory),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(directory).exists()
    print(len(results['tests']),results['errors'],results['tests'][:2])
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),dict(released=True,**results))
