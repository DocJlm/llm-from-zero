"""Rebuild all twelve lessons together. Reuse browser actions against the current ZIP."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import subprocess
import sys
import part10_preview as site
from part11_proof import ROOT,HERE,digest,pack,read,sha

SELF=Path(__file__).resolve()
PIN='49a89b47e7af2dd4a94e93d250ccf03180b65c97'
THEME=site.THEME
CATALOG=THEME/'data/catalog.json'
ENTRY=import_module('part11i-goals-20261229-site').ENTRY
CONFIG=site.CONFIG.replace('第十编','第十一编')
LABELS=['score-batch','shared-logits','gae-bias','kl-gradient','ppo-checks','group-weights',
        'verifier-slots','rollout-budget','reasoning-stages','pilot-budget','resident-kv','equation-pairs']
CHANGED={'docs/.vitepress/zip-sizes.json','docs/public/labs/archive-checksums.txt'}


def cases():
    articles={r['order']:'zh-cn/'+r['slug'] for r in read(CATALOG)
              if r['kind']=='course' and 1101<=r['order']<=1112}
    assert len(articles)==12
    files={}
    pages=[]
    for n,tag in enumerate('abcdefghijkl',1101):
        base=HERE/f'part11{tag}-goals-20261229'
        previous=read(Path(str(base)+'-site.json'))
        lab=read(Path(str(base)+'-labs.json'))
        assert previous['released'] and previous['fixtureOnly'] and not previous['errors']
        page='docs/'+articles[n]+'.md'
        assert digest(ROOT/page)==lab['pages'][page]
        different=set()
        for k,old in previous['inputs'].items():
            if k not in files:files[k]=digest(ROOT/k)
            if files[k]!=old:different.add(k)
        assert different==(CHANGED if n<=1104 else set()),different
        for suffix in ['-site.json','-site.js','-labs.json','-check.py','.md']:
            p=Path(str(base)+suffix)
            files[p.relative_to(ROOT).as_posix()]=digest(p)
        script=Path(str(base)+'-site.js').read_text('utf8').strip()
        assert script.count('__CONFIG__')==1
        pages.append((n,articles[n],script,lab,previous))
    files[CATALOG.relative_to(ROOT).as_posix()]=digest(CATALOG)
    return pages,files


def browser(work,cli,pages,archive):
    folder=work/'.vitepress/dist'
    out=work/'output/playwright'
    out.mkdir(parents=True)
    path=archive['path'].removeprefix('docs/public/')
    assert digest(folder/path)==archive['sha256']
    checks={}
    groups=(pages[:4],pages[4:8],pages[8:])
    with patch.object(site.http,'PORT',site.http.PORT+11),site.http.serve(work,folder):
        for batch in groups:
            # Each existing exercise opens its own 320 and 1280 px browser contexts.
            code=['async page=>{const results=[]']
            for n,slug,script,lab,previous in batch:
                cfg=dict(base=f'http://127.0.0.1:{site.http.PORT}/llm-from-zero/',slugs={n:slug},folder=out.as_posix(),
                         cases=dict(packages={path:archive},variants=lab['cases'],scores=lab.get('scores')))
                code.append('results.push(await ('+script.replace('__CONFIG__',json.dumps(cfg,ensure_ascii=False))+')(page))')
            code.append('return {results}}')
            program=work/'exercise.js'
            program.write_text('\n'.join(code),'utf8')
            hits=site.http.cli_run.exercise(str(cli),program)['results']
            for (n,slug,script,lab,previous),result in zip(batch,hits,strict=True):
                assert not result['errors'] and result['visits']==previous['visits'],n
                assert result['states']==previous['states'] and len(result['visits'])==4,n
                assert all(delta==0 for *_,delta in result['visits'])
                times=(ROOT/'docs'/(slug+'.md')).read_text('utf8').count('(/'+path+')')
                assert result['links']==[[w,n,path,archive['bytes'],archive['sha256']] for w in [320,1280] for _ in range(times)],n
                assert times>0
                checks[str(n)]=dict(states=len(result['states']),visits=len(result['visits']),links=len(result['links']),
                    matchedOriginal=True,downloadUpdated=lab['archive']!=archive,
                    stateHash=sha(json.dumps(result['states'],ensure_ascii=False,separators=(',',':')).encode()))
            print('checked',batch[0][0],batch[-1][0],flush=True)
    return checks


def build(work,cli):
    pages,files=cases()
    archive,raw=pack(PIN)
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(CONFIG,'utf8')
    dest=work/archive['path'].removeprefix('docs/')
    dest.parent.mkdir(parents=True)
    dest.write_bytes(raw)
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
        assert html.count('class="study '+LABELS[n-1101]+'"')==1
    print('built twelve pages',flush=True)
    summary=browser(work,cli,pages,archive)
    assert all(digest(ROOT/k)==v for k,v in files.items())
    totals={k:sum(t[k] for t in summary.values()) for k in ['states','visits','links']}
    assert list(totals.values())==[1312,48,26]
    assert [n for n,s in summary.items() if s['downloadUpdated']]==['1101','1102','1103','1104']
    return dict(pin=PIN,archive=archive,driver=digest(SELF),inputs=sha(json.dumps(files,sort_keys=True).encode()),
                pages=summary,totals=totals,fixtureOnly=True,uploaded=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='study11-',dir=ROOT) as tmp:
        report=build(Path(tmp),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(tmp).exists()
    report['released']=True
    target=SELF.with_suffix('.json')
    if target.exists():assert read(target)==report
    else:site.write(target,report)
    print('released',report['totals'])
