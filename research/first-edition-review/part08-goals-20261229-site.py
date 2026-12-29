"""Build six Part VIII pages with three widgets, two figures and both Git archives."""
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
SLUGS={r['order']:'zh-cn/'+r['slug'] for r in read(THEME/'data/catalog.json')
       if r['kind']=='course' and 800<r['order']<900}
LAB=read(SELF.with_name('part08-goals-20261229-labs.json'))
PACKS={r['path'].removeprefix('docs/public/'):r for r in LAB['archives']}
GRAPHS=[ROOT/'docs/public/images/training'/name for name in ['stability-updates.svg','continued-pretraining-loss.svg']]
CASES=dict(packages=PACKS,table=LAB['table'],counts=LAB['provenance']['counts'],scores=LAB['cards']['scores'])
ENTRY=base.ENTRY.split('import ModeBoundaryLab')[0]+"export default {extends: DefaultTheme}\n"
CONFIG=base.CONFIG.replace('平均值复核','第八编').replace('vite:{build:',
    'vite:{define:{__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:true},build:')


def snapshot():
    files=[SELF,JS,base.SELF,ROOT/'docs/.vitepress/config.mjs',
           *[THEME/name for name in ['upstream.css','style.css','branch-labs.css']],
           *[THEME/'components'/(s+'.vue') for s in ('MixtureBudget','ParallelCards','DedupPairLab')],
           *[THEME/'utils'/(s+'.mjs') for s in ('parallelCards','mixture-budget')],
           *[THEME/'data'/(s+'.json') for s in ('dedup-pair-texts','mixture-draws')],
           *[ROOT/'labs/34-data-pipeline'/name for name in ('config.json','data/oracle.json','parallel/cards.json')],
           *GRAPHS,THEME.parent/'zip-sizes.json',
           ROOT/'docs/public/labs/archive-checksums.txt',SELF.with_name('part08-goals-20261229-labs.json'),
           *[ROOT/'docs'/(slug+'.md') for slug in SLUGS.values()]]
    return {p.relative_to(ROOT).as_posix():digest(p) for p in files}


def verify(work,cli):
    before=snapshot()
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(CONFIG,'utf8')
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    for source in GRAPHS:
        graph=work/'public/images/training'/source.name
        graph.parent.mkdir(parents=True,exist_ok=True)
        graph.write_bytes(source.read_bytes())
    for rel,meta in PACKS.items():
        out=work/'public'/rel
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(subprocess.check_output(['git','show','HEAD:docs/public/'+rel],cwd=ROOT))
        assert digest(out)==meta['sha256']
    for slug in SLUGS.values():
        dst=work/(slug+'.md')
        dst.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        dst.write_text(raw.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                         cwd=ROOT,capture_output=True,timeout=240)
    if build.returncode:
        raise RuntimeError((build.stdout+build.stderr).decode('utf8','replace')[-1600:])
    folder=work/'.vitepress/dist'
    for slug in SLUGS.values():
        html=(folder/(slug+'.html')).read_text('utf8')
        assert 'katex-error' not in html and '<h1' in html,slug
    for rel,meta in PACKS.items():
        assert digest(folder/rel)==meta['sha256']
    out=work/'output/playwright'
    out.mkdir(parents=True)
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',slugs=SLUGS,folder=out.as_posix(),cases=CASES)
    program=work/'exercise.js'
    program.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with http.serve(work,folder):
        hits=http.cli_run.exercise(str(cli),program)
    assert not hits['errors'],hits['errors'][:3]
    visits=hits['visits']
    assert len(visits)==24 and {(w,n,k) for w,n,k,x in visits if x<=1}=={
        (w,n,k) for w in [320,1280] for n in [17,22] for k in SLUGS}
    assert len(hits['states'])==152
    for width in (320,1280):
        paths=[name for w,k,name,n,sha in hits['links'] if w==width and n==PACKS[name]['bytes'] and sha==PACKS[name]['sha256']]
        assert len(paths)==7 and set(paths)==set(PACKS),paths
    assert before==snapshot()
    assert len(list(out.glob('*.png')))==4
    if '--hold' in sys.argv:
        print(out.as_posix(),flush=True)
        for _ in range(300):
            if (work/'done').exists():break
            time.sleep(1)
    return dict(inputs=before,**hits,fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='inputs08-',dir=ROOT) as name:
        checks=verify(Path(name),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(name).exists()
    print(len(checks['visits']),len(checks['states']),len(checks['links']),'released')
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),dict(**checks,released=True))
