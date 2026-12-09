"""Exercise local production HTML through Playwright CLI and run the archive it downloaded."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

BUNDLE=import_module('part17-lab124-bundle')
BASE='http://127.0.0.1:4267/llm-from-zero/zh-cn'
ENTRY=BASE+'/course/17-independent-research/writing-research-reports'
GUIDE=BASE+'/labs/research-reporting'
SHOTS=ROOT/'output/playwright/part17-reporting'
JS=Path(__file__).with_suffix('.js')
ARCHIVES=['124-research-reporting/research-reporting-v2.zip','claim-edits/claim-edits.zip']


def expectations():
    original=read(ROOT/BUNDLE.LAB/"results/mechanical-v1/report.json")
    archive=read(HERE/"part17-lab123-audit.json")
    result=[]
    from fractions import Fraction
    for split in ['development','confirmation','all']:
        for metric in ['complete','micro','macro']:
            values=[]
            for policy in ['atomic','adjacent']:
                d,=[r for r in archive['tables'] if r['policy']==policy and r['split']==split]
                values.append(Fraction(d['mean_coverage']) if metric=='macro'
                              else Fraction(*d['hits' if metric=='micro' else 'complete']))
            a,b=values
            delta=100*float(b-a)
            result.append(dict(split=split,metric=metric,expected=[f"{100*float(a):.2f}%",f"{100*float(b):.2f}%",
                                f"{delta:+.2f}" if delta else "0.00"]))
    return dict(examples=read(BUNDLE.DATA),claims=original["claims"],tables=result)


def browser(cli,temp,width,theme):
    work=(temp/str(width)).resolve()
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    config=dict(entry=ENTRY,guide=GUIDE,width=width,theme=theme,
                shots=SHOTS.as_posix(),work=work.as_posix(),records=expectations(),
                paths=[Path(a).name for a in ARCHIVES])
    path=work/'run.js'
    path.write_text(JS.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    cmd=['node',cli,'-s=claim124-'+str(width)]
    try:
        subprocess.run(cmd+['open',ENTRY],check=True,capture_output=True,timeout=120)
        snap=subprocess.run(cmd+['--raw','snapshot'],capture_output=True,check=True,timeout=60)
        (work/'initial.txt').write_bytes(snap.stdout)
        proc=subprocess.run(cmd+['--raw','run-code','--filename',str(path)],capture_output=True,timeout=300)
        (work/'result.log').write_bytes(proc.stdout+b'\n'+proc.stderr)
        if proc.returncode or not proc.stdout.strip().startswith(b'{'):
            raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[:1600])
        data=json.loads(proc.stdout)
    finally:
        subprocess.run(cmd+['close'],capture_output=True,timeout=60)
    assert data['errors']==[],data['errors']
    assert data['predictions']==39 and data['legacy']==13 and data['denominators']==9 and data['files']==config['paths']
    files={}
    for name in ARCHIVES:
        file=work/Path(name).name
        public=ROOT/'docs/public/labs'/name
        dist=ROOT/'docs/.vitepress/dist/labs'/name
        assert digest(file)==digest(public)==digest(dist)
        with ZipFile(file) as z:
            assert z.testzip() is None
        files[name]=digest(file)
    assert files[ARCHIVES[0]]==BUNDLE.AUDIT.EXPECTED
    checksum=(ROOT/'docs/.vitepress/dist/labs/claim-edits/SHA256SUMS.txt').read_text().split()
    assert checksum==[files[ARCHIVES[1]],'claim-edits.zip']
    data.update(height=900,capture_height=2300,downloads=files,keyboard_reset=True,checked_claims_and_counts=True,document_fits=True,
                screenshots={name:digest(SHOTS/name) for name in data.pop('captures')})
    print(width,theme,'OK',flush=True)
    return data


if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[2])
    views=[browser(sys.argv[1],work,w,theme) for w,theme in [(360,'light'),(1280,'light'),(320,'dark')]]
    actual=BUNDLE.run_archive(work/'360/claim-edits.zip')
    assert actual==read(HERE/'part17-lab124-preflight.json')
    result=dict(build=read(HERE/'part17-lab124-build.json')['commit'],url=ENTRY,guide=GUIDE,
                runner=digest(Path(__file__)),actions=digest(JS),baseline=digest(BUNDLE.DATA),
                views=views,downloaded_exercises=actual)
    write(Path(__file__).with_suffix('.json'),result)
    print('three views, both downloads and fresh checks of 13 edits verified')
