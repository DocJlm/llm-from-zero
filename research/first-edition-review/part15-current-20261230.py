"""Build the fourteen Part XV pages together and replay all saved browser interactions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import subprocess
import sys
import part10_preview as site
from part11_proof import ROOT,HERE,digest,git,read,sha

SELF=Path(__file__).resolve()
PIN='e69af488fd279aabfb754b76b01ba0d296512c6b'
THEME=site.THEME
CATALOG=THEME/'data/catalog.json'
LABELS=["study delivery-clock","study prompt-capacity","study suffix-mask","study tool-history","study span-trail","study bm25-terms","study vector-evidence","study fusion-path","study grounded-trace","study retrieval-audit","study control-ledger","study recovery-choice","study scope-matrix","study attempt-inspector"]


def ledger(n):
    assert 1501<=n<=1514
    return f"part15{chr(97+n-1501)}-goals-20261230"


def packages(lab):
    return {item['path'].removeprefix('docs/public/'):item
            for item in (lab.get('archive'),lab.get('extra')) if item}


def cases():
    articles={r['order']:'zh-cn/'+r['slug'] for r in read(CATALOG)
              if r['kind']=='course' and 1501<=r['order']<=1514}
    assert len(articles)==14
    files={}
    pages=[]
    for n in range(1501,1515):
        base=HERE/ledger(n)
        previous=read(Path(str(base)+'-site.json'))
        lab=read(Path(str(base)+'-labs.json'))
        assert previous['released'] and previous['fixtureOnly'] and not previous['errors']
        page='docs/'+articles[n]+'.md'
        assert digest(ROOT/page)==lab['pages'][page]
        different=set()
        for k,old in previous['inputs'].items():
            if k not in files:files[k]=digest(ROOT/k)
            if files[k]!=old:different.add(k)
        assert not different,(n,different)
        for suffix in ['-site.json','-site.js','-labs.json','-check.py','.md']:
            p=Path(str(base)+suffix)
            files[p.relative_to(ROOT).as_posix()]=digest(p)
        script=Path(str(base)+'-site.js').read_text('utf8').strip()
        assert script.count('__CONFIG__')==1
        pages.append((n,articles[n],script,lab,previous))
    for key in (CATALOG,ROOT/'docs/public/favicon.svg',HERE/'part10_preview.py',HERE/'part10_audit.py'):
        files[key.relative_to(ROOT).as_posix()]=digest(key)
    return pages,files


def resources(pages):
    result={}
    for _,_,_,lab,_ in pages:
        for path,meta in packages(lab).items():
            assert result.setdefault(path,meta)==meta
    assert len(result)==4
    return result


def browser(work,cli,pages,archives):
    folder=work/'.vitepress/dist'
    out=work/'output/playwright'
    out.mkdir(parents=True)
    for path,meta in archives.items():
        assert digest(folder/path)==meta['sha256']
    checks={}
    with patch.object(site.http,'PORT',site.http.PORT+15),site.http.serve(work,folder):
        for n,slug,script,lab,previous in pages:
            cfg=dict(base=f'http://127.0.0.1:{site.http.PORT}/llm-from-zero/',slugs={n:slug},folder=out.as_posix(),
                     cases=dict(packages=packages(lab),variants=lab['cases'],scores=lab.get('scores')))
            program=work/'exercise.js'
            program.write_text(script.replace('__CONFIG__',json.dumps(cfg,ensure_ascii=False)),'utf8')
            result=site.http.cli_run.exercise(str(cli),program)
            for key in ('errors','visits','links','states'):
                assert result[key]==previous[key],(n,key)
            assert not result['errors'] and len(result['visits'])==4
            assert all(delta==0 for *_,delta in result['visits'])
            assert {k for _,_,k,_,_ in result['links']}==set(packages(lab))
            checks[str(n)]=dict(states=len(result['states']),visits=len(result['visits']),links=len(result['links']),
                matchedOriginal=True,stateHash=sha(json.dumps(result['states'],ensure_ascii=False,separators=(',',':')).encode()))
            print(n,checks[str(n)]['states'],'matched',flush=True)
            for png in out.glob(f'{n}-*.png'):
                assert png.resolve().parent==out and not png.is_symlink()
                png.unlink()
    return checks


def build(work,cli):
    pages,files=cases()
    archives=resources(pages)
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY.split('export default')[0]+"""import {defineAsyncComponent} from 'vue'
export default {extends:DefaultTheme,enhanceApp({app}){
  app.component('MermaidDiagram',defineAsyncComponent(()=>import('../../../docs/.vitepress/theme/components/MermaidDiagram.vue')))
}}
"""
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(entry,'utf8')
    (work/'.vitepress/config.mjs').write_text(config,'utf8')
    for path,meta in archives.items():
        dest=work/'public'/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(git(PIN,meta['path']))
        assert digest(dest)==meta['sha256']
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    for n,slug,*_ in pages:
        dst=work/(slug+'.md')
        dst.parent.mkdir(parents=True,exist_ok=True)
        md=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        dst.write_text(md.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],cwd=ROOT,
                          capture_output=True,timeout=420)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-900:])
    for n,slug,*_ in pages:
        html=(work/'.vitepress/dist'/(slug+'.html')).read_text('utf8')
        assert 'katex-error' not in html and 'katex-html' in html and '<h1' in html
        assert html.count('class="'+LABELS[n-1501]+'"')==1

    print('built fourteen pages',flush=True)
    summary=browser(work,cli,pages,archives)
    assert all(digest(ROOT/k)==v for k,v in files.items())
    totals={k:sum(t[k] for t in summary.values()) for k in ['states','visits','links']}
    assert totals==dict(states=4252,visits=56,links=34)
    return dict(pin=PIN,archives=archives,driver=digest(SELF),inputs=sha(json.dumps(files,sort_keys=True).encode()),
                pages=summary,totals=totals,fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='study15-',dir=ROOT) as tmp:
        report=build(Path(tmp),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(tmp).exists()
    report['released']=True
    target=SELF.with_suffix('.json')
    if target.exists():assert read(target)==report
    else:site.write(target,report)
    print('released',report['totals'])
