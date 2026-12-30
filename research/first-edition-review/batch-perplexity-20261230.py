"""Check the three revised pages in a disposable VitePress build with the actual book CSS."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess,sys,time
import part10_preview as pre
from part17_reader_zip import ROOT,HERE,digest,read

SELF=Path(__file__).resolve()
SCRIPT=SELF.with_suffix('.js')
PAGES=["docs/zh-cn/course/02-computer-python/python-install-environments.md","docs/zh-cn/course/05-text-language/perplexity.md","docs/zh-cn/course/09-modern-architectures/scaling-laws.md"]
PROBE=ROOT/'research/reading/scaling-batch-20261230.json'
SHEET=ROOT/'research/reading/diy-platform-20261230.json'
COMP=ROOT/'docs/.vitepress/theme/components/BatchPerplexity.vue'
LOGIC=ROOT/'docs/.vitepress/theme/utils/batch-perplexity.mjs'
PLOT='images/architecture-scaling/fixed-compute-v2.svg'


def snapshot():
    inputs=[ROOT/p for p in PAGES]+[SELF,SCRIPT,PROBE,SHEET,COMP,LOGIC,pre.SELF,ROOT/'tests/batch-perplexity.test.mjs',
        ROOT/'docs/.vitepress/config.mjs',ROOT/'docs/.vitepress/theme/style.css',ROOT/'docs/public'/PLOT]
    return {p.relative_to(ROOT).as_posix():digest(p) for p in inputs}


def render(work):
    entry=work/'.vitepress/theme'
    entry.mkdir(parents=True)
    (entry/'index.js').write_text(pre.ENTRY,encoding='utf8')
    (work/'.vitepress/config.mjs').write_text(pre.CONFIG.replace('第十编','分批与计分'),encoding='utf8')
    for rel in [PLOT,'favicon.svg']:
        f=work/'public'/rel
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes((ROOT/'docs/public'/rel).read_bytes())
    for name in PAGES:
        dst=work/Path(name).relative_to('docs')
        dst.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/name).read_text('utf8')
        dst.write_text(raw.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],cwd=ROOT,
                          timeout=240,capture_output=True)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-1500:])
    output=work/'.vitepress/dist'
    check={}
    for n,name in enumerate(PAGES):
        page=output/Path(name).relative_to('docs').with_suffix('.html')
        text=page.read_text('utf8')
        assert 'katex-error' not in text and '<h1' in text
        assert ('last-batch-rank' in text) if n else ('61 行适用' in text)
        assert text.count('class="ppl-order"')==int(n==1)
        if n==1:assert 'id="last-batch-rank"' in text and '3.482' in text
        check[name]=dict(sha256=digest(page),formulae=text.count('katex-html'))
    return output,check


def browse(work,output,cli):
    folder=work/'output/playwright'
    folder.mkdir(parents=True,exist_ok=True)
    routes=[Path(p).relative_to('docs').with_suffix('').as_posix() for p in PAGES]
    cfg=dict(base=f'http://127.0.0.1:{pre.http.PORT}/llm-from-zero/',routes=routes,
             folder=folder.as_posix(),samples=read(PROBE)['bySize'])
    program=work/'check.js'
    program.write_text(SCRIPT.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with pre.http.serve(work,output):
        hits=pre.http.cli_run.exercise(str(cli),program)
    assert not hits['errors'],hits['errors'][:4]
    assert len(hits['checks'])==4 and all(q['states']==390 and q['swaps']==3 for q in hits['checks'])
    assert {(r['width'],r['font']) for r in hits['checks']}=={(w,z) for w in (320,1280) for z in (17,22)}
    shots={p.name:digest(p) for p in sorted(folder.glob('*.png'))}
    assert len(shots)==8
    return dict(visits=hits,pictures=shots)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    before=snapshot()
    with TemporaryDirectory(prefix='ppl-check-',dir=ROOT) as temp:
        work=Path(temp)
        dist,html=render(work)
        print('rendered',work.name,html,flush=True)
        result=browse(work,dist,Path(sys.argv[1]).resolve(strict=True))
        assert before==snapshot()
        if '--hold' in sys.argv:
            print('verified',work.name,flush=True)
            start=time.monotonic()
            while not (work/'done').exists():
                if time.monotonic()-start>900:raise TimeoutError
                time.sleep(1)
        sizes=[f.stat().st_size for f in work.rglob('*') if f.is_file()]
    assert not Path(temp).exists()
    print('released',len(sizes),sum(sizes),flush=True)
    receipt=dict(inputs=before,html=html,**result,completeSite=False,uploaded=False,removed=True)
    if '--record' in sys.argv:
        with SELF.with_suffix('.json').open('xb') as dest:
            dest.write((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        saved=read(SELF.with_suffix('.json'))
        assert before==saved['inputs']
        assert result['visits']==saved['visits']
