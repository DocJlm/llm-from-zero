"""Verify construction, restart and first-stage measurements in the Lab109 CPU environment."""
from pathlib import Path
from io import BytesIO
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from urllib.parse import unquote
from part11_proof import ROOT,HERE,digest,sha,read,git
import sys,os,re,json,subprocess,struct,platform
import numpy as np
import PIL,torch

SELF=Path(__file__).resolve()
PIN='ddc3efe667072978ebd6883cbdcc62be75e242ac'
if not __debug__:raise ValueError('Enable assertions')
assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8
assert (str(torch.__version__),np.__version__,PIL.__version__)==('2.9.1+cpu','1.26.4','12.0.0')
mode=sys.argv[1]
wheels=Path(sys.argv[2]).resolve(strict=True)
lab='labs/109-latent-image-generation/'
prefix='research/first-edition-review/part16-'
name,count,length={'gates':('latent-construction',47,10909178),'first':('first-stage-reconstruction',125,53278764),
                   'conditional':('conditional-denoiser-recovery',104,37184013)}[mode]
rel=f'docs/public/labs/{name}/{name}.zip'
b=git(PIN,rel)
archive=dict(path=rel,bytes=len(b),sha256=sha(b))
assert sha(b)+'  '+rel[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
out={}
env=dict(os.environ)
env.update(MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONNOUSERSITE='1')
env.pop('PYTHONPATH',None)

def execute(*args):
    r=subprocess.run([sys.executable,'-B','-X','utf8',*args],env=env,cwd=work,timeout=400,capture_output=True)
    if r.returncode:
        for file in work.glob('my-recovery/*/*.log'):
            print(file.name,file.read_text('utf8',errors='replace')[-408:])
        raise RuntimeError((r.stdout+r.stderr).decode('utf8','replace')[-1470:])
    text=r.stdout.decode('utf8').strip()
    print(args[0],text[-111:],flush=True)
    return text

def gate(route):
    key='G-'+route
    dest=work/'my-gates'/key
    ref=work/(prefix+{'gates':'latent-gates','first':'first-stage/gates','conditional':'conditional-diffusion/gates'}[mode])/key
    execute(lab+'b_gate.py','--job',key,'--wheels',str(wheels),'--out',str(dest))
    current=read(dest/'report.json')
    expected=read(ref/'report.json')
    assert current['passed'] and current['optimizer_updates']==0 and current['identical_reload']
    keep=['route','seed','batch','optimizer_updates','source_rows','parameters','tensors','loss','terms','controls',
          'identical_reload','output_sha256','parameter_checks','material_report_sha256']
    for field in keep:assert current[field]==expected[field],(key,field)
    assert current['environment']['wheels']==expected['environment']['wheels']
    metrics={k:current[k] for k in ('parameters','tensors','loss','terms','output_sha256','controls','identical_reload')}
    metrics['checked_parameter_tensors']=len(current['parameter_checks'])
    assert metrics['checked_parameter_tensors']==metrics['tensors']
    if mode=='gates':
        with np.load(dest/'probe.npz',allow_pickle=False) as live,np.load(ref/'probe.npz',allow_pickle=False) as old:
            assert set(live.files)==set(old.files)
            for k in live.files:assert np.array_equal(live[k],old[k]) and live[k].dtype==old[k].dtype,(key,k)
            metrics['arrays']={k:sha(live[k].tobytes()) for k in live.files}
            if route=='VQ':
                indices=live['indices'].reshape(2,64)
                assert (indices==55).sum(1).tolist()==[26,26]
                assert len(np.unique(indices))==18
    out[key]=metrics

def recovery(route):
    key='R-'+route
    dest=work/'my-recovery'/key
    execute(lab+'b_first_resume.py','--route',route,'--gates','my-gates','--out',str(dest))
    a=read(dest/'report.json')
    ref=work/(prefix+'first-stage/recovery')/key
    b=read(ref/'report.json')
    assert a['passed'] and a['final_full_state_equal'] and a['matched_steps']==20
    assert [a[k] for k in ('before_resume','after_resume','actual_optimizer_updates')]==[7,13,40]
    assert all(a[k]==b[k] for k in ['fixed_output_sha256','continuous_trace_sha256','step8','exercise'])
    out[key]={k:v for k,v in a.items() if k!='binding'}

def evaluate(route):
    execute(lab+'b_first_measure.py','--route',route,'--seed','101','--groups','AR','X',
            '--train',prefix+'first-stage/train','--out','my-evaluation')
    for group in ['AR','X']:
        key=f'{group}-{route}-101'
        path=work/'my-evaluation'/key
        ref=work/(prefix+'first-stage/evaluation')/key
        checked={}
        for p in sorted(ref.glob('*.npz')):
            with np.load(path/p.name,allow_pickle=False) as live,np.load(p,allow_pickle=False) as old:
                assert live.files==old.files
                for k in live.files:
                    assert live[k].shape==old[k].shape and live[k].dtype==old[k].dtype
                    assert live[k].tobytes()==old[k].tobytes(),(key,p.name,k)
                checked[p.name]={k:sha(live[k].tobytes()) for k in live.files}
        assert len(checked)==(1 if group=='X' else 15 if route=='KL' else 3)
        out[key]=dict(arrays=checked,identical_fields=True)

def diffusion(route):
    key='R-'+route+'-diff'
    dest=work/'my-runs'/key
    execute(lab+'b_diffusion_resume.py','--route',route,'--gates','my-gates','--first-stage',
            prefix+'first-stage','--out',str(dest))
    ref=work/(prefix+'conditional-diffusion/recovery')/key
    a,b=read(dest/'report.json'),read(ref/'report.json')
    assert a['passed'] and a['matched_steps']==20 and a['actual_optimizer_updates']==40
    for k in ['step8','continuous_trace_sha256','final_probe_sha256','matched_checkpoint_steps','matched_fields']:
        assert a[k]==b[k],(key,k)
    with np.load(dest/'ema-step8.npz',allow_pickle=False) as live,np.load(ref/'ema-step8.npz',allow_pickle=False) as old:
        assert set(live.files)==set(old.files)
        for k in live.files:
            assert np.array_equal(live[k],old[k]) and live[k].dtype==old[k].dtype,(key,k)
        changes=np.abs(live['ema'].astype('float64')-live['reset_ema'].astype('float64'))
        assert float(changes.max())==a['ema_exercise']['maximum_absolute_change']>0
        assert int(np.count_nonzero(changes))==a['ema_exercise']['changed_ema_probe_coordinates']
    out[key]={k:v for k,v in a.items() if k!='binding'}

with TemporaryDirectory(dir=ROOT/'tmp',prefix='verify109-') as folder:
    work=Path(folder).resolve()
    sources={}
    with ZipFile(BytesIO(b)) as z:
        assert len(z.namelist())==len(set(z.namelist()))==count and sum(i.file_size for i in z.infolist())==length
        for k in z.namelist():
            assert k.startswith(name+'/') and re.fullmatch('[-a-zA-Z0-9_./]+',k) and '..' not in k and '//' not in k
            key=k[len(name)+1:]
            path=work/key
            assert path.resolve().is_relative_to(work) and not path.exists()
            data=z.read(k)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
            sources[key]=sha(data)
            if key.endswith('.py') and key.startswith(lab):assert sha(git(PIN,key))==sources[key]
    req=lab+'requirements-cpu-win-py312.txt'
    assert sources[req]=='925d4ecfe1633f6c424f41f8bfb8ce41320a1db2358dc962bc783aaa842f35c6'
    lock=re.findall(r' @ https://[^ ]+/([^/ ]+\.whl) --hash=sha256:([a-f0-9]{64})',(work/req).read_text('utf8'))
    assert len(lock)==13
    for f,h in lock:
        p=wheels/unquote(f)
        assert p.resolve().parent==wheels and digest(p)==h
    (work/'my-gates').mkdir()
    if mode=='gates':
        execute(lab+'a_read_evidence.py')
        execute(lab+'a_read_evidence.py','--group','evaluation','--case','1')
        for route in ['AE','KL','VQ','PIX-denoiser','LAT-denoiser']:gate(route)
    elif mode=='conditional':
        gate('LAT-denoiser')
        gate('PIX-denoiser')
        for route in ['PIX','AE','KL','VQ']:diffusion(route)
    else:
        (work/'my-recovery').mkdir()
        execute(prefix+'first-check.py','--out','recheck.json')
        out['reference_checks']=read(work/'recheck.json')
        for route in ['AE','KL','VQ']:
            gate(route)
            recovery(route)
            evaluate(route)
    assert all(digest(work/k)==v for k,v in sources.items())
assert not work.exists()
data=dict(design=mode,pin=PIN,archive=archive,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),sources=sources,
          results=out,python=platform.python_version(),numpy=np.__version__,pillow=PIL.__version__,torch=str(torch.__version__),
          wheels_verified=len(lock),released=True,full_training=False)
if '--record' in sys.argv:
    with SELF.with_name(SELF.stem+'-'+mode+'.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
print(mode,'released',flush=True)
