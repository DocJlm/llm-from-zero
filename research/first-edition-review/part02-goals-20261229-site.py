"""Build the ten Part II pages and Lab04 with their real download bundles and teaching widgets."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from part17_reader_zip import ROOT, digest, read, write

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
base=import_module('ruler-preview-20261228')
http=base.http
THEME=ROOT/'docs/.vitepress/theme'
SLUGS={k:'zh-cn/course/02-computer-python/'+slug for k,slug in import_module('part02-goals-20261229').SLUGS.items()}
SLUGS[4]='zh-cn/labs/practice-audit'
PACKS=read(SELF.with_name('part02-goals-20261229-cases.json'))['packages']
ENTRY=base.ENTRY.split('import ModeBoundaryLab')[0]+'export default {extends:DefaultTheme}'
CONFIG=base.CONFIG.replace('平均值复核','第二编').replace('vite:{build:',
    'vite:{define:{__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:true},build:')


def snapshot():
    files=[SELF,JS,base.SELF,ROOT/'docs/.vitepress/config.mjs',
           *[THEME/name for name in ['upstream.css','style.css','branch-labs.css']],
           *[THEME/'components'/(s+'.vue') for s in ['GitVersions','NotebookOrder','ReverseRecords','RecordWeights']],
           *[THEME/'utils'/(s+'.mjs') for s in ['git-versions','notebook-order','reverse-records']],
           *[ROOT/'docs'/(slug+'.md') for slug in SLUGS.values()]]
    return {p.relative_to(ROOT).as_posix():digest(p) for p in files}


def verify(work,cli):
    before=snapshot()
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(CONFIG,'utf8')
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    for stem,meta in PACKS.items():
        rel='labs/'+stem+'/'+stem+'.zip'
        out=work/'public'/rel
        out.parent.mkdir(parents=True)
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
    for stem,meta in PACKS.items():
        assert digest(folder/'labs'/stem/(stem+'.zip'))==meta['sha256']
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',slugs=SLUGS)
    program=work/'exercise.js'
    program.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with http.serve(work,folder):
        hits=http.cli_run.exercise(str(cli),program)
    assert not hits['errors'],hits['errors'][:3]
    visits=hits['visits']
    assert len(visits)==44 and {(w,n,k) for w,n,k,x in visits if x<=1}=={
        (w,n,k) for w in [320,1280] for n in [17,22] for k in SLUGS}
    assert len(hits['states'])==16 and len(hits['links'])==16,hits['links']
    for w,k,path,n in hits['links']:
        if isinstance(path,int):continue
        stem='first-four-labs' if k in [4,208] else 'notebook-state'
        assert n==PACKS[stem]['bytes'] and path=='labs/'+stem+'/'+stem+'.zip'
    assert before==snapshot()
    return dict(inputs=before,**hits,fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='practice-',dir=ROOT) as name:
        checks=verify(Path(name),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(name).exists()
    print(len(checks['visits']),len(checks['states']),len(checks['links']),'released')
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),dict(**checks,released=True))
