"""Build just lesson 1510 and exercise its question and link back to the original comparison."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess,sys
import part10_preview as pre
from part17_reader_zip import ROOT,HERE,digest,read

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
PAGE=ROOT/'docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md'
ROUTE=PAGE.relative_to(ROOT/'docs').with_suffix('').as_posix()
CSS=ROOT/'docs/.vitepress/theme'


def inputs():
    paths=[SELF,JS,PAGE,pre.SELF,pre.base.SELF,ROOT/'research/reading/rag-prefix-20261230.json',
           ROOT/'tests/paired-page-hits.test.mjs',CSS.parent/'config.mjs',CSS/'components/PairedPageHits.vue',
           CSS/'utils/paired-page-hits.mjs',CSS/'upstream.css',CSS/'style.css',CSS/'branch-labs.css']
    return {f.relative_to(ROOT).as_posix():digest(f) for f in paths}


def run(cli):
    before=inputs()
    with TemporaryDirectory(prefix='prefix-preview-',dir=ROOT) as temp:
        work=Path(temp)
        entry=work/'.vitepress/theme'
        entry.mkdir(parents=True)
        (entry/'index.js').write_text(pre.ENTRY,'utf8')
        (entry.parent/'config.mjs').write_text(pre.CONFIG.replace('第十编','检索核对'),'utf8')
        (work/'public').mkdir()
        (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
        dst=work/(ROUTE+'.md')
        dst.parent.mkdir(parents=True)
        dst.write_text(PAGE.read_text('utf8').replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
        res=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                           cwd=ROOT,timeout=240,capture_output=True)
        if res.returncode:raise RuntimeError((res.stdout+res.stderr).decode('utf8','replace')[-1600:])
        out=entry.parent/'dist'
        page=out/(ROUTE+'.html')
        html=page.read_text('utf8')
        assert 'katex-error' not in html and html.count('id="prefix-or-rerun"')==1
        assert '需要新命中 12 题' in html and 'class="paired-hits"' in html
        folder=work/'output/playwright'
        folder.mkdir(parents=True)
        cfg=dict(base=f'http://127.0.0.1:{pre.http.PORT}/llm-from-zero/',route=ROUTE,folder=folder.as_posix())
        program=work/'probe.js'
        program.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
        with pre.http.serve(work,out):
            result=pre.http.cli_run.exercise(str(cli),program)
        assert not result['errors'],result['errors'][:3]
        rows=result['checks']
        assert len(rows)==4 and {(r['width'],r['font']) for r in rows}=={(w,n) for w in [320,1280] for n in [17,22]}
        print('layout',[(r['width'],r['font'],r['state']['overflow']) for r in rows],flush=True)
        assert all(r['state']['overflow']<=1 for r in rows)
        shots={p.name:digest(p) for p in folder.glob('*.png')}
        assert len(shots)==4 and set(shots)=={r['image'] for r in rows}
        assert inputs()==before
        evidence=dict(inputs=before,html=digest(page),result=result,shots=shots,fullBuild=False,uploaded=False)
    assert not work.exists()
    return dict(evidence,removed=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    data=run(Path(sys.argv[1]).resolve(strict=True))
    out=SELF.with_suffix('.json')
    if sys.argv[2:]==['--save']:
        with out.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(data,stream,ensure_ascii=False,indent=2)
            stream.write('\n')
    held=read(out)
    assert held['inputs']==data['inputs'] and held['result']==data['result']
    print('removed local preview',len(data['shots']))
