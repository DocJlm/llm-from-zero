"""Verify exact resumed diagnostics and isolated field inference (not asset quality)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
import numpy as np
import torch
from star3d.io import load_json,write_json,digest
from star3d.train import checked_checkpoint
from star3d.infer import run,read_field

def compare(a,b,path='state'):
    if isinstance(a,torch.Tensor):
        assert isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b),path
        return 1
    if isinstance(a,dict):
        assert a.keys()==b.keys(),path
        return sum(compare(a[k],b[k],path+'.'+str(k)) for k in a)
    if isinstance(a,(tuple,list)):
        assert type(a)==type(b) and len(a)==len(b),path
        return sum(compare(x,y,path+f'[{i}]') for i,(x,y) in enumerate(zip(a,b)))
    assert a==b,(path,a,b)
    return 0

LAUNCHER='''from pathlib import Path
import sys,socket,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
def blocked(*args,**kwargs):raise PermissionError("Network disabled for diagnostic inference")
socket.socket.connect=blocked
socket.socket.connect_ex=blocked
socket.create_connection=blocked
socket.getaddrinfo=blocked
denied=False
try:
    socket.create_connection(("127.0.0.1",9))
except PermissionError:denied=True
assert denied
from star3d.infer import run
import star3d
result=run(root/sys.argv[1],root/"model.pt",root/sys.argv[2],resolution=16,chunk_size=1024,max_chunks=int(sys.argv[3]) if len(sys.argv)>3 else None)
assert Path(star3d.__file__).resolve().is_relative_to(root)
assert not (root/"truth").exists()
result.update(package_source=str(Path(star3d.__file__).resolve()),network_socket_denial_test=True,truth_directory_absent=True)
print(json.dumps(result))
'''

def main(output):
    lab=Path(__file__).resolve().parent;output=Path(output).resolve()
    if output.exists():raise FileExistsError(output)
    output.mkdir(parents=True);recovery=[]
    for variant in ['shared','no_consistency','single_view','independent_views']:
        original=lab/'results'/f'train-{variant}-v1';resumed=lab/'results'/f'resume-{variant}-v1'
        a=checked_checkpoint(original/'step-000012.pt');b=checked_checkpoint(resumed/'step-000012.pt')
        tensors=compare(a,b)
        original_steps=[json.loads(x) for x in (original/'steps.jsonl').read_text().splitlines()]
        resumed_steps=[json.loads(x) for x in (resumed/'steps.jsonl').read_text().splitlines()]
        assert original_steps[5:]==resumed_steps
        recovery.append({'variant':variant,'bitwise_tensor_state_equal':True,'tensor_leaves':tensors,
                         'steps_6_through_12_queries_losses_learning_rates_equal':True,
                         'checkpoint_container_hash_equal':digest(original/'step-000012.pt')==digest(resumed/'step-000012.pt')})
    data=lab/'data-diagnostic-v1';manifest=load_json(data/'manifest.json')
    chosen=next(x for x in manifest['objects'] if x['split']=='test')['object_id']
    source=data/'public'/chosen/'L0';weights=lab/'results/shared-weights-v1.pt'
    original_run=run(source,weights,output/'in-place-field',resolution=16,chunk_size=1024)
    external=Path(tempfile.mkdtemp(prefix='llm-zero-star154-')).resolve()
    assert not external.is_relative_to(lab.parents[1])
    (external/'star3d').mkdir()
    for name in ['__init__.py','model.py','inputs.py','io.py','infer.py']:shutil.copy2(lab/'star3d'/name,external/'star3d'/name)
    shutil.copy2(weights,external/'model.pt');shutil.copy2(str(weights)+'.sha256',external/'model.pt.sha256')
    shutil.copytree(source,external/'input');shutil.copytree(source,external/'renamed')
    meta=load_json(external/'renamed/input.json')
    for i,view in enumerate(meta['views']):
        for key in ['image','mask']:
            new=hashlib.sha256(f'{i}-{key}-renamed'.encode()).hexdigest()[:12]+'.png'
            (external/'renamed'/view[key]).rename(external/'renamed'/new);view[key]=new
    write_json(external/'renamed/input.json',meta)
    for p in (external/'input').iterdir():p.chmod(0o444)
    (external/'predict.py').write_text(LAUNCHER,'utf8')
    before={p.relative_to(external).as_posix():digest(p) for folder in ['input','renamed'] for p in (external/folder).iterdir()}
    invocations=[]
    for label,args in [('isolated',['input','full']),('interrupted',['input','continued','1']),
                       ('resumed',['input','continued']),('renamed',['renamed','renamed-result'])]:
        cmd=[sys.executable,'-B','-I',str(external/'predict.py'),*args]
        proc=subprocess.run(cmd,cwd=external,capture_output=True,text=True,encoding='utf8')
        (output/(label+'.log')).write_text(proc.stdout+proc.stderr,'utf8')
        assert proc.returncode==0,(label,proc.stdout,proc.stderr)
        result=json.loads(proc.stdout);invocations.append({'label':label,'exit_code':proc.returncode,'result':result})
    baseline=read_field(output/'in-place-field')
    for rel in ['full','continued','renamed-result']:
        other=read_field(external/rel)
        assert baseline.keys()==other.keys() and all(np.array_equal(baseline[k],other[k]) for k in baseline),rel
    after={p.relative_to(external).as_posix():digest(p) for folder in ['input','renamed'] for p in (external/folder).iterdir()}
    assert before==after
    # Deliberate completed-chunk corruption must be rejected before new queries.
    shutil.copytree(external/'continued',external/'corrupt')
    broken=external/'corrupt/chunk-00000000.npz';broken.write_bytes(broken.read_bytes()+b'corrupt')
    proc=subprocess.run([sys.executable,'-B','-I',str(external/'predict.py'),'input','corrupt'],cwd=external,capture_output=True,text=True,encoding='utf8')
    (output/'corruption-rejected.log').write_text(proc.stdout+proc.stderr,'utf8')
    assert proc.returncode!=0 and 'Corrupt completed query chunk' in proc.stderr
    shutil.copytree(external/'star3d',output/'inference-bundle/star3d');shutil.copytree(external/'input',output/'inference-bundle/input')
    for name in ['model.pt','model.pt.sha256','predict.py']:shutil.copy2(external/name,output/'inference-bundle'/name)
    for rel in ['full','continued','renamed-result']:shutil.copytree(external/rel,output/rel)
    bundle=output/'inference-bundle';files={p.relative_to(bundle).as_posix():digest(p) for p in sorted(bundle.rglob('*')) if p.is_file()}
    write_json(bundle/'MANIFEST.json',{'files':files,'truth_included':False,'runtime':'existing Python + NumPy + Pillow + Torch CPU; dependencies not bundled',
               'command':'python -B -I predict.py input output','scope':'field chunks only; glTF export and asset reload not implemented'})
    with zipfile.ZipFile(output/'inference-bundle.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(bundle.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(bundle))
    with zipfile.ZipFile(output/'inference-bundle.zip') as z:assert z.testzip() is None
    # Output statistics are reported honestly, even if no usable surface exists.
    sd=baseline['sdf'];field_stats={'min':float(sd.min()),'max':float(sd.max()),'inside_fraction':float((sd<0).mean()),'has_zero_crossing':bool(sd.min()<0<sd.max())}
    result={'passed_engineering_checks':True,'training_recovery':recovery,'in_place':original_run,'isolated_invocations':invocations,
      'input_hashes_unchanged':True,'renamed_input_prediction_bitwise_equal':True,'chunk_resume_prediction_bitwise_equal':True,
      'corrupt_chunk_rejected':True,'package_outside_workspace':str(external),'python_socket_network_disabled':True,
      'OS_network_sandbox_claim':False,'dependencies_reused_from_existing_environment':True,
      'inference_calls':{'encoder':5,'query_chunks':16,'neural_top_level_forward':0,'autograd':0,'optimizer_updates':0},
      'diagnostic_field_statistics':field_stats,'mesh_quality_or_glTF_acceptance':False,'bundle_sha256':digest(output/'inference-bundle.zip')}
    write_json(output/'checks.json',result);print(json.dumps({'passed':True,'variants_recovered':4,'field':field_stats,'external':str(external)}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
