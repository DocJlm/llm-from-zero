"""Review standalone Part XIV lessons that use inline examples without ZIP downloads."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import re
import subprocess
import sys
import time

import part10_preview as site
from part10_audit import BASE,sha
from part11_proof import ROOT,HERE,digest,read

SELF=Path(__file__).resolve()
CATALOG=site.THEME/'data/catalog.json'


def article(n):
    row,=[r for r in read(CATALOG) if r['kind']=='course' and r['order']==n]
    return row,'zh-cn/'+row['slug']


def preview(source,orders,widgets,extra,states,screens):
    if not __debug__:raise ValueError('Enable assertions')
    n,=orders
    _,slug=article(n)
    js=source.with_suffix('.js')
    receipt=source.with_name(source.name.replace('-site.py','-labs.json'))
    lab=read(receipt)
    page=ROOT/'docs'/(slug+'.md')
    text=page.read_text('utf8')
    assert '.zip' not in text and 'archive' not in lab
    inputs=[SELF,source,js,receipt,site.SELF,site.base.SELF,CATALOG,page,ROOT/'docs/public/favicon.svg',
            site.THEME.parent/'config.mjs',site.THEME.parent/'zip-sizes.json',ROOT/'docs/public/labs/archive-checksums.txt',
            *[site.THEME/name for name in ('upstream.css','style.css','branch-labs.css')],*[ROOT/p for p in extra]]
    def snapshot():return {p.relative_to(ROOT).as_posix():digest(p) for p in inputs}
    before=snapshot()
    assert lab['pages']=={page.relative_to(ROOT).as_posix():digest(page)}
    with TemporaryDirectory(prefix='study10-',dir=ROOT) as tmp:
        work=Path(tmp)
        (work/'.vitepress/theme').mkdir(parents=True)
        (work/'.vitepress/theme/index.js').write_text(site.ENTRY,'utf8')
        (work/'.vitepress/config.mjs').write_text(site.CONFIG,'utf8')
        (work/'public').mkdir()
        (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
        target=work/(slug+'.md')
        target.parent.mkdir(parents=True)
        target.write_text(text.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
        r=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],cwd=ROOT,
                         capture_output=True,timeout=300)
        if r.returncode:raise RuntimeError((r.stdout+r.stderr).decode('utf8','replace')[-1300:])
        folder=work/'.vitepress/dist'
        html=(folder/(slug+'.html')).read_text('utf8')
        assert 'katex-error' not in html and 'katex-html' in html and '<h1' in html
        assert html.count('class="'+widgets[n]+'"')==1 and '.zip"' not in html
        out=work/'output/playwright'
        out.mkdir(parents=True)
        config=dict(base=f'http://127.0.0.1:{site.http.PORT}/llm-from-zero/',slugs={n:slug},folder=out.as_posix(),
                    cases=dict(packages={},variants=lab['cases'],scores=lab.get('scores')))
        program=work/'exercise.js'
        program.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),'utf8')
        with site.http.serve(work,folder):
            hits=site.http.cli_run.exercise(str(Path(sys.argv[1]).resolve(strict=True)),program)
        assert not hits['errors'] and not hits['links'],hits['errors'][:3]
        assert hits['visits']==[[w,px,n,0] for w in [320,1280] for px in [17,22]]
        assert len(hits['states'])==states and len(list(out.glob('*.png')))==screens
        if '--hold' in sys.argv:
            print(out.as_posix(),flush=True)
            for _ in range(300):
                if (work/'done').exists():break
                time.sleep(1)
    assert not work.exists() and before==snapshot()
    if '--record' in sys.argv:
        output=source.with_suffix('.json')
        assert not output.exists()
        site.write(output,dict(inputs=before,**hits,released=True,fixtureOnly=True,uploaded=False))
    print(n,len(hits['states']),'states released')


def verify(source,rev,orders,tests,checks):
    n,=orders
    row,slug=article(n)
    page='docs/'+slug+'.md'
    stem=source.name.removesuffix('-check.py')
    ledger=(HERE/(stem+'.md')).read_text('utf8')
    assert rev in ledger
    goals=[]
    for line in ledger.splitlines():
        if line.startswith('| ['):
            label,goal,task,answer=line[2:-2].split(' | ')
            assert label==f'[{n}.{len(goals)+1}](../../{page})' and len(task)>=9 and len(answer)>=18
            goals.append(goal)
    for dest in re.findall(r'\]\(([^)]+)\)',ledger):
        assert dest.startswith('https://') or (HERE/dest).is_file(),dest
    base=HERE.relative_to(ROOT).as_posix()+'/'+stem
    lab,hits=[read(ROOT/(base+suffix+'.json')) for suffix in ('-labs','-site')]
    assert hits['fixtureOnly'] and hits['released'] and not hits['uploaded'] and not hits['links'] and not hits['errors']
    assert hits['visits']==[[w,px,n,0] for w in [320,1280] for px in [17,22]]
    names=set(hits['inputs'])|set(tests)|{page,base+'-site.json',base+'-labs.py'}
    with patch.object(BASE,'REVISION',rev):
        files=dict(BASE.frozen_files(names))
    assert all(digest(ROOT/k)==sha(v) for k,v in files.items())
    assert digest(SELF)==sha(files[SELF.relative_to(ROOT).as_posix()])
    assert lab['pages']=={page:sha(files[page])} and lab['driver']==sha(files[base+'-labs.py'])
    assert all(sha(files[k])==v for k,v in hits['inputs'].items())
    content=files[page].decode().replace('\r\n','\n')
    header=re.split(r'\n\S',content.split('goals:\n',1)[1],maxsplit=1)[0].splitlines()
    assert goals==row['goals'] and header==['  - '+g for g in goals]
    checks(lab,hits,None,files)
    if '--node' in sys.argv:
        subprocess.run(['node','--test','--test-reporter=tap','--test-concurrency=2',*tests],cwd=ROOT,check=True)
    print(orders,len(goals),'goals',len(hits['visits']),'views',len(hits['states']),'states')
