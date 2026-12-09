"""Exercise local production HTML through Playwright CLI and run the archive it downloaded."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

BUNDLE=import_module('part17-lab122-bundle')
BASE='http://127.0.0.1:4267/llm-from-zero/zh-cn'
ENTRY=BASE+'/course/17-independent-research/capability-improvement-project'
GUIDE=BASE+'/labs/capability-project'
SHOTS=ROOT/'output/playwright/part17-capability-recheck'
JS=Path(__file__).with_suffix('.js')
ARCHIVES=['122-capability-project/capability-project-v2.zip','answer-pairs/answer-pairs.zip']


def browser(cli,temp,width,theme):
    work=(temp/str(width)).resolve()
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    config=dict(entry=ENTRY,guide=GUIDE,width=width,theme=theme,
                shots=SHOTS.as_posix(),work=work.as_posix(),records=dict(cases=read(BUNDLE.CASES)['cases'],groups=read(BUNDLE.DATA)['groups']),
                paths=[Path(a).name for a in ARCHIVES])
    path=work/'run.js'
    path.write_text(JS.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    cmd=['node',cli,'-s=pairs122b-'+str(width)]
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
    assert data['states']==108 and data['files']==config['paths']
    files={}
    for name in ARCHIVES:
        file=work/Path(name).name
        public=ROOT/'docs/public/labs'/name
        dist=ROOT/'docs/.vitepress/dist/labs'/name
        assert digest(file)==digest(public)==digest(dist)
        with ZipFile(file) as z:
            assert z.testzip() is None
        files[name]=digest(file)
    assert files[ARCHIVES[0]]==read(BUNDLE.DATA)['archive']
    checksum=(ROOT/'docs/.vitepress/dist/labs/answer-pairs/SHA256SUMS.txt').read_text().split()
    assert checksum==[files[ARCHIVES[1]],'answer-pairs.zip']
    data.update(height=900,capture_height=2300,downloads=files,keyboard_reset=True,checked_cells_and_ids=True,document_fits=True,
                screenshots={name:digest(SHOTS/name) for name in data.pop('captures')})
    print(width,theme,'OK',flush=True)
    return data


if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[2])
    views=[browser(sys.argv[1],work,w,theme) for w,theme in [(360,'light'),(1280,'light'),(320,'dark')]]
    assert BUNDLE.bind()==read(BUNDLE.DATA)
    actual=BUNDLE.run_archive(work/'360/answer-pairs.zip',work/'360/capability-project-v2.zip')
    result=dict(build=read(HERE/'part17-lab123-build.json')['commit'],url=ENTRY,guide=GUIDE,
                runner=digest(Path(__file__)),actions=digest(JS),baseline=digest(BUNDLE.DATA),
                views=views,downloaded_exercises=actual)
    write(Path(__file__).with_suffix('.json'),result)
    print('all views, both archives, recovered groupings and all 36 script results verified')
