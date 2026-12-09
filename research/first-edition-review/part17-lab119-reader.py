"""Exercise local production HTML through Playwright CLI and run the archive it downloaded."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import re

from part17_reader_zip import HERE,ROOT,digest,read,write

BUNDLE=import_module('part17-lab119-bundle')
BASE='http://127.0.0.1:4267/llm-from-zero/zh-cn'
PREVIOUS=BASE+'/course/17-independent-research/designing-controlled-comparisons#missing-condition'
ENTRY=BASE+'/course/17-independent-research/learning-from-failed-experiments#rounded-endpoints'
GUIDE=BASE+'/labs/failure-evidence#rounding-reader'
SHOTS=ROOT/'output/playwright/part17-intervals'
JS=Path(__file__).with_suffix('.js')
AUDIT=HERE/'part17-lab119-precision.json'
ARCHIVES=['119-failure-evidence/failure-evidence-v1.zip','failure-intervals/failure-intervals.zip']
LAB=Path('labs/119-failure-evidence')


def browser(cli,temp,width,theme):
    work=(temp/str(width)).resolve()
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    audit=read(AUDIT)
    archives=read(ROOT/LAB/'archived-cases-v1.json')['cases']
    records=[{k:r[k] for k in ['cases','source_sha256','report_sha256','alpha']} for r in audit['runs'].values()]
    config=dict(entry=ENTRY,guide=GUIDE,previous=PREVIOUS,width=width,theme=theme,
                shots=SHOTS.as_posix(),work=work.as_posix(),archives=archives,records=records,
                paths=[Path(a).name for a in ARCHIVES])
    path=work/'run.js'
    path.write_text(JS.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    cmd=['node',cli,'-s=intervals119-'+str(width)]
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
    assert data['observed']==66 and data['unresolved']==2 and data['files']==config['paths']
    hashes={}
    for name in ARCHIVES:
        file=work/Path(name).name
        public=ROOT/'docs/public/labs'/name
        dist=ROOT/'docs/.vitepress/dist/labs'/name
        assert digest(file)==digest(public)==digest(dist)
        with ZipFile(file) as z:
            assert z.testzip() is None
        hashes[name]=digest(file)
    assert hashes[ARCHIVES[0]]==audit['original']['archive']
    manifest=(ROOT/'docs/.vitepress/dist/labs/failure-intervals/SHA256SUMS.txt').read_text().split()
    assert manifest==[hashes[ARCHIVES[1]],'failure-intervals.zip']
    data.update(height=900,capture_height=1750,download_sha256=hashes,keyboard_reset=True,
                fits=True,archive_cases=3,interval_records=33,display_digits=[4,8],lab118_regression=True,
                screenshots={name:digest(SHOTS/name) for name in data.pop('captures')})
    print(width,theme,'OK',flush=True)
    return data


def run_guide(file):
    commands=re.findall(r'^python .*$',(ROOT/'docs/zh-cn/labs/failure-evidence.md').read_text(encoding='utf8'),re.M)
    assert len(commands)==3
    results=[]
    expected=read(AUDIT)['runs']
    with TemporaryDirectory(prefix='intervals-guide-') as tmp, ZipFile(file) as zipfile:
        root=Path(tmp).resolve()
        for name,h in read(BUNDLE.MANIFEST)['members'].items():
            f=(root/name).resolve()
            assert f.is_relative_to(root)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(zipfile.read('failure-intervals/'+name))
            assert digest(f)==h
        data=read(root/LAB/'normal-scenarios-v1.json')
        data['alpha']=0.1
        write(root/'my-input.json',data)
        for line,key in zip(commands,['original','boundary','alpha10'],strict=True):
            tokens=line.split()
            assert tokens[0]=='python' and tokens[-5:][0]==(LAB/'interpret_v2.py').as_posix()
            out=(root/tokens[-1]).resolve()
            assert out.is_relative_to(root)
            summary=json.loads(subprocess.check_output([sys.executable,*tokens[1:]],cwd=root,timeout=30))
            assert summary==read(out/'summary.json')
            assert digest(out/'report.json')==summary['report_sha256']
            assert read(out/'report.json')['cases']==expected[key]['cases']
            results.append(dict(command=line,summary_sha256=digest(out/'summary.json'),cases=len(summary['cases'])))
    return results


if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[2])
    views=[browser(sys.argv[1],work,w,theme) for w,theme in [(360,'light'),(1280,'light'),(320,'dark')]]
    file=work/'360/failure-intervals.zip'
    offline=BUNDLE.offline(file)
    expected=read(HERE/'part17-lab119-offline.json')
    assert all(expected[k]==v for k,v in offline.items())
    result=dict(build=read(HERE/'part17-lab119-build.json')['commit'],url=ENTRY,guide=GUIDE,
                runner=digest(Path(__file__)),actions=digest(JS),baseline=digest(AUDIT),
                views=views,downloaded_supplement_replayed=offline,guide_runs=run_guide(file))
    write(Path(__file__).with_suffix('.json'),result)
    print('all three views, two downloads, three guide commands and all archived scenarios passed')
