"""Recheck the final small-screen changes on the actual local VitePress server."""
from pathlib import Path
from importlib import import_module
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time
from part17_reader_zip import ROOT,HERE,digest,read,write

source=import_module('reverse-records-20261227-site')
SELF=Path(__file__).resolve()
COMPONENT=ROOT/'docs/.vitepress/theme/components/ReverseRecords.vue'


SERVER=HERE/'reader-runs-20261227-layout.mjs'
PAGE='http://127.0.0.1:4418/llm-from-zero/zh-cn/course/02-computer-python/variables-branches-loops#read-backwards'


def check(work,cli):
    before=SELF.with_name(SELF.stem+'-before.json')
    first=read(before)
    assert first['source']==source.PIN and first['manifest']==read(source.SELF.with_suffix('.json'))['build']['manifest']
    failure=first['zeroFirst'][0]
    assert failure['width']==320 and failure['size']==22
    assert failure['readings'][-1]['record']==['2 / 4','14'] and not failure['readings'][-1]['inside']
    prior=subprocess.check_output(['git','show',source.PIN+':'+COMPONENT.relative_to(ROOT).as_posix()],cwd=ROOT)
    assert prior.split(b'<style')[0]==COMPONENT.read_bytes().split(b'<style')[0]
    params=dict(url=PAGE,folder=work.as_posix())
    program=SELF.with_suffix('.js')
    script=work/'touch.js'
    script.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(params)),'utf8')
    result=source.http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors']
    rows=result['results']
    assert len(result['pictures'])==2 and len(rows)==14
    assert {(r['width'],r['size'],r['sample']) for r in rows}=={
        (w,s,n) for w,s in [(320,22),(320,17),(340,22),(360,22),(390,17),(390,22),(768,22)] for n in (0,1)}
    assert all(r['overflow']<=1 for r in rows)
    examples=read(source.proof)['basic']
    for r in rows:
        readings=r['readings']
        expected=examples[r['sample']*3]['printed']
        totals=[0]+[d[-1] for d in expected]
        assert [a['record'] for a in readings]==[[f'{i} / 4',str(v)] for i,v in enumerate(totals)],r
        assert all(a['inside'] and a['h']>=43.9 for a in readings),r
        assert max(abs(v['top']-readings[0]['top']) for v in readings)<=1,r
    for pic in result['pictures']:pic['sha256']=digest(work/pic['file'])
    print(len(rows),'fixed-coordinate runs',len(rows)*4,'taps',flush=True)
    return dict(**result,driver=digest(SELF),owner=digest(SERVER),browser=digest(program),before=digest(before),
                component=digest(COMPONENT),sameLogic=True)


def serve(base):
    dest=SELF.with_suffix('.json')
    assert not dest.exists()
    with TemporaryDirectory(prefix='record-taps-',dir=base) as t:
        work=Path(t)
        print(work.name,flush=True)
        with (work/'dev.log').open('xb') as log:
            server=subprocess.Popen(['node','--max-old-space-size=3400',SERVER,work],
                                     cwd=ROOT,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT)
            try:
                for _ in range(900):
                    assert server.poll() is None,(work/'dev.log').read_text('utf8','replace')[-1200:]
                    if (work/'checked.json').is_file():break
                    time.sleep(1)
                result=read(work/'checked.json')
                assert result['component']==digest(COMPONENT)
                for pic in result['pictures']:assert pic['sha256']==digest(work/pic['file'])
            finally:
                if server.poll() is None:server.communicate(input=b'close\n',timeout=60)
            assert server.returncode==0
    assert not work.exists()
    write(dest,result)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    base=Path(sys.argv[2]).resolve(strict=True)
    if sys.argv[1]=='serve':serve(base)
    else:
        work,=base.glob('record-taps-*')
        assert (work/'ready').read_text('utf8')=='/llm-from-zero/'
        if sys.argv[1]=='test':
            write(work/'visits.json',check(work,Path(sys.argv[3])))
        elif sys.argv[1]=='finish':
            (work/'visits.json').replace(work/'checked.json')
        else:raise ValueError('unknown action')
