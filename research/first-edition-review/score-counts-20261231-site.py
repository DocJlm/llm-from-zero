"""Render lesson 1112 and its prerequisite using the book's styles. Keep hashes, not generated pages."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time
import part10_preview as preview
from part17_reader_zip import ROOT,digest,read

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
THEME=ROOT/'docs/.vitepress/theme'
paths={'zh-cn/course/11-reinforcement/evaluating-reasoning-training':'score-counts',
       'zh-cn/course/11-reinforcement/group-relative-objectives':'_5-同样的负优势-长短回答怎么平均'}


def inputs():
    files=[SELF,JS,preview.SELF,preview.base.SELF,THEME.parent/'config.mjs',
           ROOT/'research/manifests/task-variants-20261231.json',ROOT/'tests/score-counts.test.mjs',
           *[ROOT/'docs'/(key+'.md') for key in paths],
           *[THEME/k for k in ('style.css','upstream.css','branch-labs.css','components/ScoreCounts.vue',
                               'components/EquationPairs.vue','components/GroupWeights.vue',
                               'components/study-controls.css','utils/score-counts.mjs','utils/group-weights.mjs',
                               'utils/equation-pairs.mjs','data/lab65-equations.json')]]
    return {p.relative_to(ROOT).as_posix():digest(p) for p in files}


def test(cli,hold):
    before=inputs()
    expected=read(ROOT/'research/manifests/task-variants-20261231.json')['denominators']
    with TemporaryDirectory(dir=ROOT,prefix='score-preview-') as target:
        work=Path(target).resolve(strict=True)
        entry=work/'.vitepress/theme'
        entry.mkdir(parents=True)
        (entry/'index.js').write_text(preview.ENTRY,'utf8')
        (entry.parent/'config.mjs').write_text(preview.CONFIG.replace('第十编','验证题数'),'utf8')
        (work/'public').mkdir()
        (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
        for route in paths:
            dst=work/(route+'.md')
            dst.parent.mkdir(parents=True,exist_ok=True)
            text=(ROOT/'docs'/(route+'.md')).read_text('utf8')
            dst.write_text(text.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
        build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                             cwd=ROOT,capture_output=True,timeout=240)
        if build.returncode:raise RuntimeError((build.stdout+build.stderr).decode('utf8','replace')[-1650:])
        out=entry.parent/'dist'
        pages={}
        for route,key in paths.items():
            path=out/(route+'.html')
            html=path.read_text('utf8')
            assert html.count('id="'+key+'"')==1 and 'katex-error' not in html
            assert 'katex-html' in html
            if 'evaluating' in route:assert 'class="study score-counts"' in html and 'class="study equation-pairs"' in html
            pages[route]=digest(path)
        first,second=[name+'#'+key for name,key in paths.items()]
        folder=work/'output/playwright'
        folder.mkdir(parents=True)
        cfg=dict(base=f'http://127.0.0.1:{preview.http.PORT}/llm-from-zero/',first=first,second=second,
                 folder=folder.as_posix(),expected=expected)
        probe=work/'probe.js'
        probe.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
        with preview.http.serve(work,out):
            report=preview.http.cli_run.exercise(str(cli),probe)
        assert not report['errors'],report['errors'][:3]
        cases=report['cases']
        assert len(cases)==8 and {(c['width'],c['font']) for c in cases}=={(w,n) for w in (320,390,768,1280) for n in (17,22)}
        assert all(c['count']==len(expected) and c['linked'] and c['worst']<=1 and c['minTarget']>=44 for c in cases)
        images={f.name:digest(f) for f in folder.glob('*.png')}
        assert len(images)==8 and images.keys()=={c['image'] for c in cases}
        assert before==inputs()
        print([(c['width'],c['font'],c['layout'],c['worst']) for c in cases],flush=True)
        if hold:
            print('preview',work.name,flush=True)
            end=time.monotonic()+600
            while not (work/'done').exists():
                if time.monotonic()>end:raise TimeoutError('preview expired')
                time.sleep(1)
        assert before==inputs()
    assert not work.exists()
    return dict(inputs=before,pages=pages,probe=report,images=images,fullSite=False,uploaded=False,released=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    result=test(Path(sys.argv[1]).resolve(strict=True),'--hold' in sys.argv)
    if '--record' in sys.argv:
        with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write('\n')
    print('verified',len(result['images']),sum(v['count'] for v in result['probe']['cases']))
