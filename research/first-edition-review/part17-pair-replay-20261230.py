"""Check both CPU ranks at each recovery boundary in the distributed Lab121 reader package."""
from pathlib import Path
import sys,json,platform,os,subprocess,re
from tempfile import TemporaryDirectory
from part11_proof import ROOT,HERE,read,digest,git,sha
import torch
import torch.distributed as dist
import numpy as np
SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')
from io import BytesIO
from zipfile import ZipFile
pin='ca507382ea60004bb74b6782736e2534a5a27a2c'
packages=["docs/public/labs/121-small-lm-project/small-lm-project-v3.zip","docs/public/labs/cpu-pair/cpu-pair.zip"]
def get(i):
    key=packages[i]
    raw=git(pin,key)
    assert sha(raw)+'  '+key[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    return ZipFile(BytesIO(raw))
lab='labs/121-small-lm-project/'
assert dist.is_available() and dist.is_gloo_available()
print(platform.python_version(),torch.__version__,np.__version__,flush=True)
with TemporaryDirectory(dir=ROOT/'tmp',prefix='paired161-') as folder:
    work=Path(folder).resolve()
    hashes={}
    with get(1) as z:
        names=z.namelist()
        assert len(names)==len(set(names))==41
        for k in names:
            assert k.startswith('cpu-pair/') and '..' not in k and '//' not in k and re.fullmatch('[-a-zA-Z0-9_./]+',k)
            rel=k.split('/',1)[1]
            p=work/rel
            assert p.resolve().is_relative_to(work) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read(k))
            hashes[rel]=digest(p)
            if rel.endswith('.py'):assert digest(ROOT/rel)==hashes[rel]
    env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='')
    env.pop('PYTHONPATH',None)
    proc=subprocess.run([sys.executable,'-E','-B','-X','utf8',lab+'run_cpu_pair.py','--output','my-pair'],
                        cwd=work,env=env,capture_output=True)
    out=work/'my-pair'
    if proc.returncode:
        for p in sorted(out.glob('*.stderr')):
            if p.stat().st_size:print(p.name,p.read_bytes().decode('utf8','replace')[-506:])
        raise RuntimeError(proc.stderr.decode('utf8','replace')[-772:])
    audit=read(out/'audit.json')
    records=read(out/'boundaries.json')
    print('Gloo',audit['next_starts_by_rank'],audit['first_gradient_max_abs'],flush=True)
    assert audit['passed'] and audit['rank_sampler_states_distinct'] and not audit['GPU_executed']
    assert audit['new_updates']==8 and audit['new_target_presentations']==512
    assert [v['step'] for v in records]==[2,4] and all(len(v['equal'])==9 and all(v['equal'].values()) for v in records)
    files_equal=[v['continuous_sha256']==v['other_sha256'] for v in records]
    assert all(read(out/(name+'-exit.json'))==[0,0] for name in ('continuous','prefix','resumed'))
    assert all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
result=dict(pin=pin,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=sha(git(pin,packages[1])),
            python=platform.python_version(),torch=str(torch.__version__),numpy=np.__version__,inputs=hashes,
            boundaries=records,files_equal=files_equal,updates=8,targets=512,backend='gloo',device='cpu',
            next_starts=audit['next_starts_by_rank'],gradients=audit['first_gradient_max_abs'],released=True)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write('\n')
print('released',files_equal)
