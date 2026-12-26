"""Build and review the frozen article with the previous no-narration pages as the baseline."""
from importlib import import_module
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import time

from part17_reader_zip import HERE,ROOT,read,digest,write

SELF=Path(__file__).resolve()
OLD='5413a61bca6dfdffaa3d58d15144f378cb128c52'
REV='6a88835a7f610e99e02f7aa4aa6101b50c909842'
LESSON='zh-cn/papers/gpt-2.html'
ANCHOR='/llm-from-zero/zh-cn/papers/gpt-2#sample-unit'
prior=import_module('animal-prefixes-20261226')
base=prior.prior
physical=import_module('physical-stage-20261214')


def build(out):
    assert out.parent.parent==ROOT/'.references' and out.parent.name.startswith('gpt2-preview-')
    assert not out.exists() and shutil.disk_usage(out.parent).free>2_050_000_000
    physical.REV=REV
    tracked=physical.check_source()
    diff=physical.git('diff','--name-only',OLD,REV,'--',*physical.INPUTS)
    assert diff=='docs/zh-cn/papers/gpt-2.md',diff
    out.mkdir()
    start=time.monotonic()
    env=dict(GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3')
    cmd=['node','--max-old-space-size=4864','--max-semi-space-size=8',
         'scripts/stage-pages.mjs',physical.PREVIEW]
    log=out/'build.log'
    trace=out/'samples.jsonl'
    with log.open('xb') as stdout,trace.open('x') as readings:
        subprocess.run(['node','scripts/build-catalog.mjs'],cwd=ROOT,stdout=stdout,stderr=subprocess.STDOUT,check=True)
        with subprocess.Popen(cmd,cwd=ROOT,env={**os.environ,**env,'LLM_BOOK_REVIEW_DIR':str(out)},
                              stdout=stdout,stderr=subprocess.STDOUT) as child:
            physical.monitor.watch(child,readings,start)
            code=child.wait()
    print(log.read_text('utf8',errors='replace')[-360:],flush=True)
    assert code==0 and tracked==physical.check_source()
    stats=[json.loads(row) for row in trace.read_text('utf8').splitlines()]
    folder,=out.glob('pages-*')
    data=read(folder/'manifest.json')
    assert not data['uploaded'] and data['tag']==physical.PREVIEW
    stamp=dict(source=REV,manifest=digest(folder/'manifest.json'),samples=digest(trace),log=digest(log),
               code=code,settings=env,command=cmd,node=physical.node_version(),uploaded=False,
               git_objects=tracked,changed=diff,seconds=round(time.monotonic()-start,1),
               min_free=min(s[7] for s in stats),peak_private=max(s[1]+s[3] for s in stats))
    write(out/'build.json',stamp)
    print(stamp['seconds'],data['files'],flush=True)


def ui(out,cli):
    stage,stamp=base.stage(out)
    assert stamp['source']==REV
    result=read(out/'rehearsal-search.json')
    q=result['extra'][0]
    assert q['query']=='五百次续写' and q['top'][0]==ANCHOR
    code=SELF.with_suffix('.js')
    cfg=dict(base=f'http://127.0.0.1:{base.http.PORT}/llm-from-zero/',out=out.as_posix(),target=ANCHOR,term=q['query'])
    driver=out/'article.js'
    driver.write_text(code.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with base.http.serve(out,stage/'pages'):
        steps=base.http.cli_run.exercise(str(cli),driver)
    assert not steps['errors'],steps['errors'][:3]
    assert [(r['width'],r['size']) for r in steps['results']]==[
        (w,s) for w in [320,390,1440] for s in [17,22]]
    for row in steps['results']:
        row['sha256']=digest(out/row['file'])
    steps.update(program=digest(code),manifest=stamp['manifest'],runner=digest(Path(base.http.cli_run.__file__)))
    write(out/'observations.json',steps)
    print([(r['width'],r['size'],r['data']['excess']) for r in steps['results']],flush=True)


def compare(old,out):
    first,earlier=base.stage(old)
    stage,stamp=base.stage(out)
    assert earlier['source']==OLD and stamp['source']==REV
    assert earlier==read(HERE/'animal-prefixes-20261226.json')['stage']
    a,b=first/'pages',stage/'pages'
    def html(folder):
        return {p.relative_to(folder).as_posix() for p in (folder/'zh-cn').rglob('*.html')}
    paths=html(b)
    assert len(paths)==556 and html(a)==paths
    changed=sorted(n for n in paths if base.main_body(a/n)!=base.main_body(b/n))
    print('changed',len(changed),changed[:4],flush=True)
    assert changed==[LESSON]
    content=base.main_body(b/LESSON).decode()
    assert 'id="sample-unit"' in content and 'katex-error' not in content
    assert 'id="sample-unit"' not in base.main_body(a/LESSON).decode()
    page=ROOT/'docs/zh-cn/papers/gpt-2.md'
    assert '五百次续写' in page.read_text('utf8')
    oldmap,current=read(first/'manifest.json'),read(stage/'manifest.json')
    assert current['release']==oldmap['release'] and current['historicalOnly']==oldmap['historicalOnly']
    paths={i['path']:i for i in current['release']}
    sums='labs/archive-checksums.txt'
    assert (a/sums).read_bytes()==(b/sums).read_bytes()
    seen=set()
    for row in (b/sums).read_text('utf8').splitlines():
        h,name=row.split('  ',1)
        assert name not in seen
        seen.add(name)
        if name in paths:
            assert not (b/name).exists() and h==paths[name]['sha256']
            filename=stage/'release'/paths[name]['name']
        else:
            filename=b/name
        assert digest(filename)==h
    assert len(seen)==198 and len(paths)==29 and paths.keys()<=seen
    site=prior.walk_site(b)
    assert site==read(HERE/'animal-prefixes-20261226.json')['navigation']
    print('site',site,flush=True)
    layout=read(out/'observations.json')
    assert layout['manifest']==stamp['manifest'] and layout['program']==digest(SELF.with_suffix('.js'))
    assert not layout['errors'] and layout['runner']==digest(Path(base.http.cli_run.__file__))
    for row in layout['results']:
        assert digest(out/row['file'])==row['sha256']
        assert row['data']['page']<=1 and row['data']['numerics']==[1]*3
        assert row['data']['excess']<=1 and row['data']['visible']
    search=read(out/'rehearsal-search.json')
    assert search['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert search['current']['manifest']==stamp['manifest'] and search['current']['commit']==REV
    assert search['before']==read(old/'rehearsal-search.json')['current']
    assert search['queries']==758 and search['targets']==92 and not search['unrouted']
    assert len(search['carried'])==36 and search['current']['documents']==search['before']['documents']+1
    assert search['empty']==read(old/'rehearsal-search.json')['empty']
    assert len(search['extra'])==3 and all(ANCHOR==x['top'][0] for x in search['extra'])
    assert not search['changedTargets'] and not search['unrouted']
    for r in search['deltas']:
        assert all(h.startswith('/llm-from-zero/zh-cn/papers/gpt-2#') for h in r['add']+r['drop'])
    title=read(out/'catalog-title-check.json')
    assert title['script']==digest(HERE/'catalog-title-check-20261215.mjs') and title['entry']==search['current']['index']
    assert title['commit']==REV and sum(v['first'] for v in title['totals'].values())==556
    logs=(out/'node.log').read_text('utf8').splitlines()
    assert all(key in logs for key in ['# tests 724','# pass 724','# fail 0','# skipped 0','# cancelled 0','# todo 0'])
    study=ROOT/'research/reading'/SELF.name
    receipt=ROOT/'research/manifests'/SELF.with_suffix('.json').name
    assert read(receipt)['program']==digest(study)
    samples=read(receipt)['measurements']
    for x in samples.values():
        assert x['records']==500
    counts=[x['different_outputs'] for name,x in samples.items() if 'conditional-' in name or name.endswith('conditional.txt')]
    assert counts==[488,492,494,500,500,500]
    for n in counts[:3]:
        assert f'>{n}</td>' in content
    print('deltas',len(search['deltas']),search['changedTargets'],flush=True)
    result=dict(program=digest(SELF),baseline=OLD,build=stamp,study=digest(receipt),changed=changed,
                pages=len(html(b)),node_tests=724,tests_log=digest(out/'node.log'),navigation=site,
                headings=title['totals'],search=search,layout=layout,download_count=len(seen),
                archives=digest(b/sums),uploaded=False)
    write(SELF.with_suffix('.json'),result)
    print('verified',len(changed),len(seen),len(layout['results']))




def finish(old,out,record,first):
    assert record==(Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/previews/gpt2-reading-table-20261226').resolve()
    assert (record/'working-directory.txt').read_text('utf8')==out.as_posix()
    assert out.parent.parent==ROOT/'.references' and out.parent.name.startswith('gpt2-preview-')
    compare(old,out)
    current=read(SELF.with_suffix('.json'))
    assert current['program']==digest(SELF) and current['build']['source']==REV
    original=read(first/'first-check.json')
    assert original['build']['source']=='540effeb8d11d0081656177505ad0daeecfc24d4'
    assert original['program']==digest(first/'first-check.py') and original['layout']['program']==digest(first/'first-check.js')
    layout=original['layout']
    assert layout['manifest']==original['build']['manifest']==digest(next(first.glob('pages-*/manifest.json')))
    pairs=[]
    for previous,after in zip(layout['results'],current['layout']['results'],strict=True):
        assert previous['width']==after['width'] and previous['size']==after['size']
        assert previous['sha256']==digest(first/previous['file'])
        assert previous['data']['excess']=={320:129,390:59,1440:0}[after['width']]
        assert previous['data']['page']==0 and after['data']['excess']==0
        pairs.append(dict(width=after['width'],size=after['size'],old=previous['data']['excess'],
                          new=after['data']['excess'],previous_shot=previous['sha256']))
        shutil.copyfile(out/after['file'],record/after['file'])
        assert digest(record/after['file'])==after['sha256']
    for file in ['catalog-title-check.json','rehearsal-search.json','observations.json','reader.log']:
        shutil.copyfile(out/file,record/file)
    assert digest(out/'node.log')==digest(record/'node.log')==current['tests_log']
    for name in ['build.json','build.log','samples.jsonl']:
        assert digest(out/name)==digest(record/name)
    assert current['build']['manifest']==digest(record/'manifest.json')
    assert not read(record/'manifest.json')['uploaded']
    path=next(out.glob('pages-*'))/'pages'/LESSON
    shutil.copyfile(path,record/'gpt-2.html')
    current['lesson_html']=digest(record/'gpt-2.html')
    current['before']=dict(commit=original['build']['source'],manifest=layout['manifest'],results=pairs,
                           metrics=digest(first/'first-check.json'))
    write(SELF.with_suffix('.json'),current)
    write(record/'complete.json',dict(manifest=digest(record/'manifest.json'),source=REV,
                                      summary=digest(SELF.with_suffix('.json'))))
    print('saved',current['lesson_html'],flush=True)


def temporary_build(record):
    import tempfile
    scratch=ROOT/'.references'
    assert scratch.resolve()==scratch
    assert record==(Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/previews/gpt2-reading-table-20261226').resolve()
    with tempfile.TemporaryDirectory(dir=scratch,prefix='gpt2-preview-') as tmp:
        holder=Path(tmp).resolve()
        assert holder.parent==scratch
        out=holder/'review'
        (record/'working-directory.txt').write_text(out.as_posix(),'utf8')
        build(out)
        for name in ['build.json','build.log','samples.jsonl']:
            shutil.copyfile(out/name,record/name)
        shutil.copyfile(next(out.glob('pages-*/manifest.json')),record/'manifest.json')
        deadline=time.monotonic()+25*60
        while time.monotonic()<deadline:
            if (record/'complete.json').is_file():
                proof=read(record/'complete.json')
                if proof['manifest']==digest(record/'manifest.json') and proof['source']==REV:
                    print('verified',REV,flush=True)
                    return
            time.sleep(3)
        raise SystemExit('No completed QA record before temporary checkout closed')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3:
        raise SystemExit('build REPORT or ui TEST CLI or finish BASE TEST REPORT FIRST')
    paths=[Path(item).resolve() for item in sys.argv[2:]]
    {'build':temporary_build,'compare':compare,'ui':ui,'finish':finish}[sys.argv[1]](*paths)
