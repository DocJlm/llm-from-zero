"""Exercise local production HTML through Playwright CLI and run the archive it downloaded."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

BUNDLE=import_module('part17-lab120-bundle')
BASE='http://127.0.0.1:4267/llm-from-zero/zh-cn'
ENTRY=BASE+'/course/17-independent-research/linking-results-runs-and-resources'
GUIDE=BASE+'/labs/research-records'
SHOTS=ROOT/'output/playwright/part17-records'
JS=Path(__file__).with_suffix('.js')
ARCHIVES=['120-research-records/research-records-v1.zip','record-evidence/record-evidence.zip']


def browser(cli,temp,width,theme):
    work=(temp/str(width)).resolve()
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    config=dict(entry=ENTRY,guide=GUIDE,width=width,theme=theme,
                shots=SHOTS.as_posix(),work=work.as_posix(),records=read(BUNDLE.DATA),
                paths=[Path(a).name for a in ARCHIVES])
    path=work/'run.js'
    path.write_text(JS.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    cmd=['node',cli,'-s=records120-'+str(width)]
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
    assert data['totalStates']==62 and data['files']==config['paths']
    assert data['packets']==[p['variant'] for p in config['records']['variants']]
    assert data['legacyTime']==['unknown_end','authored_confirmed_end_170']
    assert data['legacyPackets']==[True,True,False,False,True,False]
    files={}
    for name in ARCHIVES:
        file=work/Path(name).name
        public=ROOT/'docs/public/labs'/name
        dist=ROOT/'docs/.vitepress/dist/labs'/name
        assert digest(file)==digest(public)==digest(dist)
        with ZipFile(file) as z:
            assert z.testzip() is None
        files[name]=digest(file)
    assert files[ARCHIVES[0]]==read(BUNDLE.AUDIT)['archive']['sha256']
    checksum=(ROOT/'docs/.vitepress/dist/labs/record-evidence/SHA256SUMS.txt').read_text().split()
    assert checksum==[files[ARCHIVES[1]],'record-evidence.zip']
    data.update(height=900,capture_height=1800,downloads=files,keyboard_slider=True,
                checked_all_bars=True,checked_merged_intervals=True,reset=True,document_fits=True,
                screenshots={name:digest(SHOTS/name) for name in data.pop('captures')})
    print(width,theme,'OK',flush=True)
    return data


if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[2])
    views=[browser(sys.argv[1],work,w,theme) for w,theme in [(360,'light'),(1280,'light'),(320,'dark')]]
    downloaded=work/'360/record-evidence.zip'
    assert BUNDLE.run_archive(downloaded)==read(BUNDLE.DATA)
    result=dict(build=read(HERE/'part17-lab120-build.json')['commit'],url=ENTRY,guide=GUIDE,
                runner=digest(Path(__file__)),actions=digest(JS),baseline=digest(BUNDLE.DATA),
                views=views,downloaded_exercises_match_retained_data=True)
    write(Path(__file__).with_suffix('.json'),result)
    print('all views, two ZIPs, and a fresh run from the browser download checked')
