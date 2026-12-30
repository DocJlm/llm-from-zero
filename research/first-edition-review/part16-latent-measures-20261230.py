"""Run the remaining four Lab109 reader packages separately in short-lived directories."""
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
mode=sys.argv[1]
size,name,total=dict(noise=(62,'denoising-diagnostics',50052889),repeats=(3909,'training-repeats',119140398),
                     sample=(1318,'conditional-ddim',103450015),steps=(1673,'ddim-step-pairs',58913552))[mode]
root='research/first-edition-review/part16-'
lab='labs/109-latent-image-generation/'
rec=root+'conditional-diffusion'
first=root+'first-stage'
path='docs/public/labs/'+('conditional-ddim' if mode=='steps' else name)+'/'+name+'.zip'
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
        execute(lab+'b_denoising_measure.py','--job',key,'--train',rec+'/train','--gates',rec+'/gates',
                '--first-stage',first,'--out',target)
        saved=rec+'/evaluation/'+key
        a,b=[read(work/p/'report.json') for p in [target,saved]]
        assert a['checkpoint_sha256']==b['checkpoint_sha256'] and a['results']==b['results'],key
        check='my-'+route+'-check.json'
        execute(root+'lab109-noise-check.py','--route',route,'--record',rec,'--evaluation','my-evaluation',
                '--first-stage',first,'--out',check)
        compare(check,saved+'/recheck.json')
        r=read(work/check)
        counts[route]={k:r[k] for k in ('verified_train_steps','verified_prediction_images','verified_per_image_errors_including_zero')}
        if route=='KL':
            execute(lab+'b_noise_input_baseline.py','--evaluation',target,'--first-stage',first,'--out','my-copy.json')
            counts['baseline']=compare('my-copy.json',rec+'/kl-dev-copy-input.json')
    return counts

def check_repeats():
    result={}
    for kind,old in [('first',lab+'results/b-training-repeats-v1/summary.json'),
                     ('denoising','docs/public/labs/training-repeats/denoising.json')]:
        dest='my-'+kind+'.json'
        execute(root+kind+'-statistics.py','--out',dest)
        result[kind]=compare(dest,old)
    execute(root+'kl-diagnostic-grid.py','--out','my-grid')
    previous=rec+'/kl-dev64-grid/'
    a,b=[read(work/p/'grid.json') for p in ['my-grid',previous]]
    assert a['seeds']==b['seeds']==[101,202,303] and a['time']==64 and a['split']=='dev'
    assert a['ids']==b['ids'] and len(a['ids'])==72 and a['cells']==b['cells'] and len(a['cells'])==9
    with np.load(work/'my-grid/predictions.npz',allow_pickle=False) as x,np.load(work/previous/'predictions.npz',allow_pickle=False) as y:
        assert x.files==y.files and all(x[k].dtype==y[k].dtype and np.array_equal(x[k],y[k]) for k in x.files)
        result['arrays']=len(x.files)
    result['cells']=a['cells']
    execute(root+'generation-statistics.py','--routes','AE','KL','VQ','--out','my-generation')
    for k in ('summary.json','by-condition.csv'):
        current=work/'my-generation'/k
        prior=work/rec/'latent-repeats'/k
        assert current.read_bytes()==prior.read_bytes()
        result[k]=digest(current)
    with (work/'my-generation/by-condition.csv').open(encoding='utf8',newline='') as f:
        result['table_rows']=sum(1 for _ in csv.DictReader(f))
    return result

def check_sampling():
    job='S-VQ-101-n16-s1-r11'
    base=[lab+'b_conditional_sample.py','--job',job,'--diffusion',rec,'--first-stage',first]
    target='my-samples/'+job
    execute(*base,'--stop-after-conditions','1','--out','my-prefix')
    execute(*base,'--resume-from','my-prefix','--out',target)
    matched=[]
    for p in sorted((work/rec/'samples'/job).glob('*/receipt.json')):
        directory=work/target/p.parent.name
        row=read(directory/p.name)
        assert row==read(p),p.parent.name
        for name,d in row['files'].items():assert digest(directory/name)==d
        matched.append(p.parent.name)
    assert len(set(matched))==24
    execute(root+'lab109-sample-check.py','--job',job,'--diffusion',rec,'--first-stage',first,'--samples',
            'my-samples','--out','my-vq-check.json')
    x=read(work/'my-vq-check.json')
    y=read(work/rec/'sample-checks'/(job+'.json'))
    for k in ('slots','matched','accepted','passed_conditions','first_batch_replayed_steps','midpoint_reloaded','decoder_images_checked'):
        assert x[k]==y[k],k
    execute(lab+'b_sample_controls.py','--diffusion',rec,'--first-stage',first,'--out','controls.json')
    return dict(conditions=matched,check=x,controls=compare('controls.json',rec+'/sample-controls.json'))

def check_steps():
    execute(root+'lab109-sample-steps.py','--out','my-steps.json')
    h=compare('my-steps.json',rec+'/sample-steps.json')
    data=read(work/'my-steps.json')
    assert data['pairs']==read(work/'docs/public/labs/conditional-ddim/steps.json')['pairs']
    for pair in data['pairs']:
        for k,rows in pair['transitions'].items():
            for tag,value in rows.items():
                assert value==sum(c['transitions'][k][tag] for c in pair['conditions'].values())
    return dict(jobs=data['jobs'],paired_slots=data['paired_slots'],sha256=h)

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
    result={'noise':check_noise,'repeats':check_repeats,'steps':check_steps,'sample':check_sampling}[mode]()
    assert all(digest(work/k)==d for k,d in files.items())
assert not work.exists()
receipt=dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archive,mode=mode,
             inputs=sha(json.dumps(files,sort_keys=True).encode()),results=result,python=platform.python_version(),
             torch=str(torch.__version__),pillow=PIL.__version__,numpy=np.__version__,released=True,training=False)
if '--record' in sys.argv:
    with SELF.with_name(SELF.stem+'-'+mode+'.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(receipt,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write('\n')
print(mode,'released',flush=True)
