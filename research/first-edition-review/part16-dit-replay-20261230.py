"""Replay the DiT reader probes, padding, restart branches and archived window counts on CPU."""
from pathlib import Path
import io, json, os, sys, subprocess, platform, re, csv
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from part11_proof import ROOT,HERE,read,digest,sha,git
import torch,numpy as np,PIL

SELF=Path(__file__).resolve()
PIN='c57e38a54ec391f03aee1208c8db7f614bc8a2f2'
if not __debug__:raise ValueError('Enable assertions')
assert sys.version_info[:2]==(3,12)
assert (str(torch.__version__),np.__version__,PIL.__version__)==('2.9.1+cpu','1.26.4','12.0.0')
lab='labs/110-diffusion-transformer/'
review='research/first-edition-review/part16-lab110'
wheels=Path(sys.argv[1]).resolve(strict=True)
packages=["docs/public/labs/dit-gradients/dit-gradients.zip","docs/public/labs/dit-gradients/dit-padding.zip","docs/public/labs/dit-resume/dit-resume.zip","docs/public/labs/dit-resume/dit-profile.zip"]
archive=[]
results={}
env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONNOUSERSITE='1')
env.pop('PYTHONPATH',None)

def execute(file,*args,stdlib=False):
    cmd=[sys.executable,'-B','-X','utf8']+(['-S'] if stdlib else [])+[lab+file,*args]
    proc=subprocess.run(cmd,cwd=work,env=env,capture_output=True,timeout=450)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8',errors='replace')[-1350:])
    print(file,'ok',flush=True)
    return proc.stdout

def probe():
    a=[json.loads(execute('a_read_evidence.py','--group',group,*args)) for group,args in
       [('foundations',['--case','1']),('components',[])]]
    assert all(v for v in a)
    before=json.loads(execute('b_verify_probe.py'))
    execute('b_probe.py','--wheels',wheels,'--out','my-probe')
    after=json.loads(execute('b_verify_probe.py','--report','my-probe'))
    assert before==after and before['models_checked']==16 and before['backward_records']==36
    folder=work/'my-probe'
    prior=work/(review+'/probe-v1')
    for name in ('layouts.json','gradients.json','controls.json'):
        assert read(folder/name)==read(prior/name),name
    m=read(folder/'manifest.json')
    assert m['registered_jobs']==0 and m['status']=='complete'
    table=read(folder/'gradients.json')
    assert table['optimizer_updates']==24 and len(table['records'])==12
    return dict(saved=before,backwards=table['backward_passes'],updates=table['optimizer_updates'],
                checkpoints_verified=all(v['reload_identical'] for v in read(folder/'layouts.json').values()),
                unchanged={k:digest(prior/k) for k in ('controls.json','gradients.json','layouts.json')})

def padding():
    execute('d_padding.py','--out','my-padding.json')
    r=read(work/'my-padding.json')
    frozen=read(work/(review+'-padding.json'))
    assert r['valid']==17 and r['slots']==24 and r['updates']==0 and r['comparisons']==2
    assert r['records']==[row for row in frozen['records'] if row['model']=='D64-L4-P2']
    return r

def restored():
    for i in (8,9):execute('d_read_traces.py','--step',str(i))
    execute('d_resume_lesson.py','--out','my-replay.json')
    r=read(work/'my-replay.json')
    old=read(work/(review+'-resume-lesson.json'))
    assert all(r[k]==v for k,v in old.items()),[k for k,v in old.items() if r[k]!=v]
    assert r['exact_replay_steps']==list(range(8,21)) and len(r['rejected'])==7
    assert r['registered_updates']==0 and r['diagnostic_only_updates']==52
    return {k:v for k,v in r.items() if k not in ('records','rejected')} | dict(rejected=len(r['rejected']))

def windows():
    base=json.loads(execute('d_read_windows.py',stdlib=True))
    ae=json.loads(execute('d_read_windows.py','--model','AE','--csv','my-windows.csv',stdlib=True))
    folder=work/(review+'/d05-summary')
    table=work/'my-windows.csv'
    saved=read(folder/'audit.json')
    assert table.read_bytes()==(folder/'windows.csv').read_bytes() and digest(table)==saved['table_sha256']
    for r in [base,ae]:
        assert r['verified_windows']==96 and r['measured_presentations']==115200 and r['new_updates']==0
        assert len(r['profiles'])==2
    with table.open(encoding='utf8',newline='') as f:
        assert sum(1 for _ in csv.DictReader(f))==96
    return dict(windows=96,measured_presentations=115200,sha256=digest(table),new_updates=0)

for i,fun in enumerate([probe,padding,restored,windows]):
    path=packages[i]
    raw=git(PIN,path)
    assert sha(raw)+'  '+path[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='dit110-') as folder:
        work=Path(folder).resolve()
        entries={}
        with ZipFile(io.BytesIO(raw)) as z:
            keys=z.namelist()
            assert len(keys)==len(set(keys))==[69,24,42,424][i]
            assert sum(x.file_size for x in z.infolist())==[5230959,10960053,18154565,13359373][i]
            for key in keys:
                assert key.startswith(Path(path).stem+'/') and '..' not in key and '//' not in key and re.fullmatch('[-a-zA-Z0-9_./]+',key)
                rel=key.split('/',1)[1]
                p=work/rel
                assert p.resolve().is_relative_to(work) and not p.exists()
                data=z.read(key)
                entries[rel]=sha(data)
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data)
                if rel.endswith('.py'):assert digest(ROOT/rel)==entries[rel]
        results[fun.__name__]=fun()
        assert all(digest(work/k)==v for k,v in entries.items())
        archive.append(dict(path=path,sha256=sha(raw),bytes=len(raw),entries=len(entries)))
    assert not work.exists()
    print(fun.__name__,'released',flush=True)

report=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archives=archive,
            python=platform.python_version(),torch=str(torch.__version__),numpy=np.__version__,pillow=PIL.__version__,
            results=results,released=True,full_training=False)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
