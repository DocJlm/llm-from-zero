"""Build the two changed pages in a disposable directory, using the book's Markdown and CSS."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time
import part10_preview as pre
from part17_reader_zip import ROOT, HERE, digest, read

SELF=Path(__file__).resolve()
CASE=HERE/'adam-epsilon-20261230.json'
ARTICLE='docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md'
PAPER='docs/zh-cn/papers/ultrascale-pipeline.md'
ASSETS=['docs/.vitepress/theme/components/AdamEpsilon.vue','docs/.vitepress/theme/utils/adam-epsilon.mjs','tests/adam-epsilon.test.mjs']
OUT=ROOT/'output/playwright'
INITIAL='zh-cn/course/04-neural-networks/optimizers-and-learning-rate'


def run(work, cli):
    entry=work/'.vitepress/theme'
    entry.mkdir(parents=True)
    (entry/'index.js').write_text(pre.ENTRY,encoding='utf8')
    (work/'.vitepress/config.mjs').write_text(pre.CONFIG.replace('第十编','优化器与流水线'),encoding='utf8')
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    for name in (ARTICLE,PAPER):
        path=work/Path(name).relative_to('docs')
        path.parent.mkdir(exist_ok=True,parents=True)
        raw=(ROOT/name).read_text('utf8')
        path.write_text(raw.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),encoding='utf8')
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                          cwd=ROOT,timeout=240,capture_output=True)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-1250:])
    folder=work/'.vitepress/dist'
    math=[]
    for name in (ARTICLE,PAPER):
        html=(folder/Path(name).relative_to('docs').with_suffix('.html')).read_text('utf8')
        assert 'katex-error' not in html and 'katex-html' in html
        assert html.count('class="adam-epsilon"')==int(name==ARTICLE)
        assert ('id="adam-epsilon"' in html) if name==ARTICLE else ('#adam-epsilon' in html)
        math.append(html.count('katex-html'))
    url=f'http://127.0.0.1:{pre.http.PORT}/llm-from-zero/'
    with pre.http.serve(work,folder):
        if cli=='--hold':
            print('ready',work.name,url+INITIAL+'#adam-epsilon',math,flush=True)
            start=time.monotonic()
            while not (work/'done').exists():
                time.sleep(1)
                if time.monotonic()-start>1200:raise TimeoutError
            return
        js=SELF.with_suffix('.js')
        inputs=[ARTICLE,PAPER,*ASSETS]
        target=work/'trial.js'
        with TemporaryDirectory(prefix='epsilon-',dir=OUT) as temp:
            config=dict(base=url,folder=Path(temp).as_posix(),cases=read(CASE)['rows'],lesson=INITIAL)
            target.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
            data=pre.http.cli_run.exercise(cli,target)
            assert data['errors']==[] and len(data['runs'])==4
            assert {(v['width'],v['font']) for v in data['runs']}=={(w,n) for w in (320,1280) for n in (17,22)}
            assert all(v['states']==54 for v in data['runs'])
            for row in data['runs']:
                image=Path(temp)/row['image']
                row['png']=digest(image)
                del row['image']
        assert not Path(temp).exists()
        files=[SELF,js,CASE,pre.SELF,ROOT/'docs/.vitepress/config.mjs',ROOT/'research/reading/optimizer-order-20261230.json',
               ROOT/'tests/adam-order.test.mjs',ROOT/'research/reading/adam-notation-20261230.json',
               *[ROOT/k for k in inputs]]
        return dict(files={p.relative_to(ROOT).as_posix():digest(p) for p in files},math=math,**data)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    OUT.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='epsilon-review-',dir=ROOT) as temp:
        folder=Path(temp)
        result=run(folder,sys.argv[1])
    assert not folder.exists()
    if result:
        result['temporaryRemoved']=True
        print(json.dumps(result,ensure_ascii=False))
        if '--record' in sys.argv:
            dest=SELF.with_name(SELF.stem+'-notation.json')
            with dest.open('x',encoding='utf8',newline='\n') as record:
                json.dump(result,record,ensure_ascii=False,indent=2)
                record.write('\n')
