"""Evaluate a frozen denoiser on a different Python build while preserving its training identity."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from part11_proof import ROOT,HERE,git,read,digest,sha
import sys, re, json, subprocess, platform, os, csv
import torch,numpy as np,PIL

SELF=Path(__file__).resolve()
PIN='ddc3efe667072978ebd6883cbdcc62be75e242ac'
if not __debug__:raise ValueError('Enable assertions')
assert sys.version_info[:2]==(3,12) and (str(torch.__version__),np.__version__,PIL.__version__)==('2.9.1+cpu','1.26.4','12.0.0')
mode='noise'
size,name,total=62,'denoising-diagnostics',50052889
root='research/first-edition-review/part16-'
lab='labs/109-latent-image-generation/'
rec=root+'conditional-diffusion'
first=root+'first-stage'
path='docs/public/labs/'+(name)+'/'+name+'.zip'
blob=git(PIN,path)
assert sha(blob)+'  '+path[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
archive=dict(path=path,sha256=sha(blob),entries=size,bytes=len(blob))
env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONNOUSERSITE='1')
env.pop('PYTHONPATH',None)
def execute(*args):
    r=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=work,env=env,timeout=600,capture_output=True)
    if r.returncode:raise RuntimeError((r.stdout+r.stderr).decode('utf8',errors='replace')[-1040:])
    print(args[0],r.stdout.decode('utf8')[-102:].strip(),flush=True)
def compare(new,original):
    assert read(work/new)==read(work/original),(new,original)
    return digest(work/new)

def check_noise():
    counts={}
    for route in ('KL','AE','VQ','PIX'):
        key='DE-'+route+'-101'
        target='my-evaluation/'+key
        execute(script,'--route',route,'--out',target)
        saved=rec+'/evaluation/'+key
        a,b=[read(work/p/'report.json') for p in [target,saved]]
        assert a['checkpoint_sha256']==b['checkpoint_sha256'] and a['results']==b['results'],key
        assert a['binding']==b['binding'] and not a['resumed_training']
        assert a['source']==digest(ROOT/script) and a['evaluation_environment']['python']==platform.python_version()
        table=read(ROOT/'docs/.vitepress/theme/data/denoising-diagnostics.json')
        for split,block in a['results'].items():
            visible=table[split][route]
            assert len(block['ids'])==visible['n'] and len(visible['times'])==len(block['by_time'])==8
            assert block['mean_over_eight_times']==visible['means']
            for t,row in zip(visible['times'],visible['rows'],strict=True):
                expected=block['by_time'][str(t)]['scores']
                assert {k:v['mse'] for k,v in expected.items()}==row and len(row)==5
        check='my-'+route+'-check.json'
        execute(root+'lab109-noise-check.py','--route',route,'--record',rec,'--evaluation','my-evaluation',
                '--first-stage',first,'--out',check)
        compare(check,saved+'/recheck.json')
        r=read(work/check)
        counts[route]={k:r[k] for k in ('verified_train_steps','verified_prediction_images','verified_per_image_errors_including_zero')}
        if route=='KL':
            execute(lab+'b_noise_input_baseline.py','--evaluation',target,'--first-stage',first,'--out','my-copy.json')
            current=read(work/'my-copy.json')
            previous=read(work/rec/'kl-dev-copy-input.json')
            assert current.pop('evaluation_receipt')==digest(work/target/'report.json')
            assert previous.pop('evaluation_receipt')==digest(work/saved/'report.json')
            assert current==previous
            counts['baseline']=dict(receipts=[digest(work/x/'report.json') for x in (target,saved)],times=current['times'])
    return counts

with TemporaryDirectory(prefix='evidence109-',dir=ROOT/'tmp') as temp:
    work=Path(temp).resolve()
    files={}
    with ZipFile(BytesIO(blob)) as z:
        assert len(z.namelist())==len(set(z.namelist()))==size and sum(row.file_size for row in z.infolist())==total
        for k in z.namelist():
            assert k.startswith(name+'/') and re.fullmatch('[-a-zA-Z0-9_./]+',k) and '..' not in k and '//' not in k
            rel=k[len(name)+1:]
            p=work/rel
            assert p.resolve().is_relative_to(work) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            data=z.read(k)
            p.write_bytes(data)
            files[rel]=sha(data)
            if rel.endswith('.py'):assert files[rel]==sha(git(PIN,rel))
    script=lab+'b_saved_diagnostics.py'
    with (work/script).open('xb') as f:f.write((ROOT/script).read_bytes())
    result=check_noise()
    assert digest(work/script)==digest(ROOT/script)
    assert all(digest(work/k)==d for k,d in files.items())
assert not work.exists()
receipt=dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archive,mode=mode,supplement=digest(ROOT/script),
             inputs=sha(json.dumps(files,sort_keys=True).encode()),results=result,python=platform.python_version(),
             torch=str(torch.__version__),pillow=PIL.__version__,numpy=np.__version__,released=True,training=False)
if '--record' in sys.argv:
    with SELF.with_name(SELF.stem+'-'+mode+'.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(receipt,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write('\n')
print(mode,'released',flush=True)
