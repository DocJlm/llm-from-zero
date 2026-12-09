"""Exercise local production HTML through Playwright CLI and run the archive it downloaded."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

BUNDLE=import_module('part17-lab121-bundle')
BASE='http://127.0.0.1:4267/llm-from-zero/zh-cn'
ENTRY=BASE+'/course/17-independent-research/small-language-model-project'
GUIDE=BASE+'/labs/small-lm-project'
SHOTS=ROOT/'output/playwright/part17-small-lm'
JS=Path(__file__).with_suffix('.js')
ARCHIVES=['121-small-lm-project/small-lm-project-v3.zip','cpu-pair/cpu-pair.zip']


def browser(cli,temp,width,theme):
    work=(temp/str(width)).resolve()
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    config=dict(entry=ENTRY,guide=GUIDE,width=width,theme=theme,
                shots=SHOTS.as_posix(),work=work.as_posix(),trace=read(BUNDLE.DATA),
                paths=[Path(a).name for a in ARCHIVES])
    path=work/'run.js'
    path.write_text(JS.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    cmd=['node',cli,'-s=pair121-'+str(width)]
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
    assert data['states']==[[s,r,k] for s in [2,4] for r in [0,1] for k in ['restored','reset']]
    assert data['files']==config['paths']
    files={}
    for name in ARCHIVES:
        file=work/Path(name).name
        public=ROOT/'docs/public/labs'/name
        dist=ROOT/'docs/.vitepress/dist/labs'/name
        assert digest(file)==digest(public)==digest(dist)
        with ZipFile(file) as z:
            assert z.testzip() is None
        files[name]=digest(file)
    assert files[ARCHIVES[0]]==read(BUNDLE.RUN/'stage.json')['v3']
    checksum=(ROOT/'docs/.vitepress/dist/labs/cpu-pair/SHA256SUMS.txt').read_text().split()
    assert checksum==[files[ARCHIVES[1]],'cpu-pair.zip']
    data.update(height=900,capture_height=1800,downloads=files,keyboard_reset=True,document_fits=True,
                screenshots={name:digest(SHOTS/name) for name in data.pop('captures')})
    print(width,theme,'OK',flush=True)
    return data


if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[2])
    views=[browser(sys.argv[1],work,w,theme) for w,theme in [(360,'light'),(1280,'light'),(320,'dark')]]
    downloaded=work/'360/cpu-pair.zip'
    index=read(BUNDLE.INDEX)
    assert digest(downloaded)==index['sha256']
    dest=(work/'fresh').resolve()
    dest.mkdir()
    with ZipFile(downloaded) as z:
        assert sorted(z.namelist())==sorted('cpu-pair/'+k for k in index['members'])
        for name,h in index['members'].items():
            file=(dest/name).resolve()
            assert file.is_relative_to(dest)
            file.parent.mkdir(exist_ok=True,parents=True)
            file.write_bytes(z.read('cpu-pair/'+name))
            assert digest(file)==h
    lab=dest/'labs/121-small-lm-project'
    assert read(lab/'trace.json')==read(BUNDLE.DATA)
    cmd=[sys.executable,'-E','-B','-X','utf8','labs/121-small-lm-project/run_cpu_pair.py','--output','my-pair']
    proc=subprocess.run(cmd,cwd=dest,capture_output=True,timeout=1100)
    (work/'replay.log').write_bytes(proc.stdout+proc.stderr)
    assert proc.returncode==0,proc.stderr[-800:]
    pair=dest/'my-pair'
    audit=read(pair/'audit.json')
    assert audit['passed'] and audit['new_updates']==8 and audit['new_target_presentations']==512
    baseline=read(BUNDLE.RUN/'audit.json')
    for key in ['state_comparisons','next_starts_by_rank','first_gradient_max_abs']:
        assert audit[key]==baseline[key]
    for name in ['continuous','prefix','resumed']:
        assert read(pair/(name+'-exit.json'))==[0,0]
        old=read(BUNDLE.RUN/name/'run.json')
        run=read(pair/name/'run.json')
        for key in ['identity','history','validation','new_updates','new_target_presentations']:
            assert run[key]==old[key]
    result=dict(build=read(HERE/'part17-lab121-build.json')['commit'],url=ENTRY,guide=GUIDE,
                runner=digest(Path(__file__)),actions=digest(JS),baseline=digest(BUNDLE.DATA),views=views,
                replay_scope='360px download, new same-environment run, compared identity, histories, validation, counts and first gradient checks',
                members=len(index['members']),replay_audit=audit,replay_boundaries=read(pair/'boundaries.json'),
                replay_files={p.relative_to(pair).as_posix():digest(p) for p in sorted(pair.rglob('*')) if p.is_file()})
    write(Path(__file__).with_suffix('.json'),result)
    print('all views, both archives and new CPU pair run checked')
