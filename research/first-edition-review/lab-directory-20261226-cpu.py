"""Open the active fourth-part download in isolation and run three CPU entry points."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
import subprocess
import json
import os
import sys

from part17_reader_zip import ROOT,digest,write

SELF=Path(__file__).resolve()
SCRIPTS=[
 'labs/13-modules-and-training/modules_training.py',
 'labs/15-batches-loss-optimization/batches_loss_optimization.py',
 'labs/17-training-diagnostics/training_diagnostics.py'
]


def probe(python):
    archive=ROOT/'docs/public/labs/neural-networks/neural-networks-v1.zip'
    h=digest(archive)
    marker=ROOT/'docs/public/labs/archive-checksums.txt'
    assert h+'  '+archive.relative_to(ROOT/'docs/public').as_posix() in marker.read_text('utf8').splitlines()
    env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='')
    rows=[]
    with TemporaryDirectory(prefix='exercise-cpu-') as folder:
        cwd=Path(folder)
        with ZipFile(archive) as z:
            for member in z.infolist():
                assert (cwd/member.filename).resolve().is_relative_to(cwd)
            z.extractall(cwd)
        versions=json.loads(subprocess.check_output([python,'-I','-B','-X','utf8','-c',
            'import json,sys,torch,numpy;print(json.dumps([sys.version.split()[0],torch.__version__,numpy.__version__]))'],
            env=env,cwd=cwd))
        print(versions,flush=True)
        for script in SCRIPTS:
            assert digest(cwd/script)==digest(ROOT/script)
            args=[script]
            if script.startswith('labs/17-'):
                args+=['--device','cpu']
            doc=(cwd/script).with_name('README.md')
            assert ' '.join(args) in doc.read_text('utf8')
            run=subprocess.run([python,'-B','-X','utf8',*args],env=env,cwd=cwd,capture_output=True,timeout=210)
            print(script,run.returncode,len(run.stdout),run.stdout[:290].decode('utf8','replace'),
                  run.stderr[-330:].decode('utf8','replace'),flush=True)
            assert run.returncode==0 and run.stdout.strip()
            data=json.loads(run.stdout)
            if script==SCRIPTS[0]:
                history=data['regression']['history']
                assert [a['step'] for a in history]==list(range(100))
                for a,b in zip(history,history[1:]):
                    assert all(a[key+'_after']==b[key] for key in ['weight','bias','loss'])
                facts=dict(adjacent=99,first_loss=history[0]['loss'],last_loss=history[-1]['loss_after'])
            elif script==SCRIPTS[1]:
                assert [o['name'] for o in data['optimizers']]==['sgd','momentum','adam','adamw']
                a,b,c,d=data['accumulation']
                assert all(abs(a[k]-b[k])<1e-12 for k in ('weight','bias','loss'))
                assert abs(a['weight']-c['weight'])>1e-9
                assert [r['optimizer_steps'] for r in (a,b,c,d)]==[1,1,1,2]
                facts={r['mode']:r['weight'] for r in (a,b,c,d)}
            else:
                assert data['device_check']=='cpu'
                assert data['good']['loss']<data['zero_lr']['loss']
                facts={k:data[k] for k in ('good','zero_lr','shuffled_features','id_memorization')}
            print(facts,flush=True)
            rows.append(dict(args=args,script=digest(cwd/script),readme=digest(doc),exit=run.returncode,facts=facts,
                        stdout_bytes=len(run.stdout),stdout=sha256(run.stdout).hexdigest(),
                        stderr_bytes=len(run.stderr),stderr=sha256(run.stderr).hexdigest()))
    assert not cwd.exists()
    write(SELF.with_suffix('.json'),dict(program=digest(SELF),archive=h,versions=versions,runs=rows))


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    probe(Path(sys.argv[1]).resolve(strict=True))
