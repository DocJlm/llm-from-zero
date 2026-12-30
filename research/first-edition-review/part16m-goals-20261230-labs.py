from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/latent-image-generation.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from part11_proof import git
from part16_public import public_files
from io import BytesIO,StringIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from PIL import Image
from collections import Counter
import sys,subprocess,statistics,csv,math,platform
import torch
import numpy as np

pin='c57e38a54ec391f03aee1208c8db7f614bc8a2f2'
packages=["docs/public/labs/latent-construction/latent-construction.zip","docs/public/labs/first-stage-reconstruction/first-stage-reconstruction.zip","docs/public/labs/denoising-diagnostics/denoising-diagnostics.zip","docs/public/labs/training-repeats/training-repeats.zip","docs/public/labs/conditional-ddim/conditional-ddim.zip","docs/public/labs/conditional-ddim/ddim-step-pairs.zip","docs/public/labs/conditional-denoiser-recovery/conditional-denoiser-recovery.zip"]
archives=[]
sums=git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
def archive(i):
    path=packages[i]
    b=git(pin,path)
    assert sha(b)+'  '+path[12:] in sums
    with ZipFile(BytesIO(b)) as z:
        keys=z.namelist()
        prefix=Path(path).stem+'/'
        assert len(set(keys))==len(keys)==[47,125,62,3909,1318,1673,104][i]
        assert all(k.startswith(prefix) and re.fullmatch('[-a-zA-Z0-9_./]+',k) and '..' not in k and '//' not in k for k in keys)
        a={k[len(prefix):]:z.read(k) for k in keys}
    archives.append(dict(path=path,bytes=len(b),sha256=sha(b),entries=len(a)))
    return a

groups=['latent-construction','first-reconstruction','training-repeats','denoising-diagnostics','conditional-ddim']
dirs=['docs/public/labs/'+q+'/' for q in groups]
paths=subprocess.check_output(['git','ls-tree','--name-only','-r',pin,'--',*dirs],cwd=ROOT).decode().splitlines()
public=dict(public_files(pin,[k for k in paths if not k.endswith('.zip')]))
assets={k:sha(v) for k,v in public.items()}
assert len(assets)==926
def load(i,k):return json.loads(public[dirs[i]+k+'.json'])
def pixels(data):
    with Image.open(BytesIO(data)) as img:return np.array(img.convert('RGB'))

theme=ROOT/'docs/.vitepress/theme/data'
lab='labs/109-latent-image-generation/'
review='research/first-edition-review/part16-'
d=read(theme/'latent-image-examples.json')
for item in d['sources']:
    p=ROOT/item['path']
    assert p.stat().st_size==item['bytes'] and digest(p)==item['sha256']
a=archive(0)
q=read(ROOT/d['sources'][2]['path'])
check='research/check-latent-image-answers-v1.py'
entry=lab+'a_read_evidence.py'
index=lab+'a-evidence-v1.json'
gate=review+'latent-gates/G-VQ/'
script=lab+'b_vq_positions.py'
def put(key,data):
    p=work/key
    assert p.resolve().is_relative_to(work) and not p.exists()
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data)
def launch(*args):
    return subprocess.check_output([sys.executable,'-B','-X','utf8',*args],cwd=work,timeout=120)
with TemporaryDirectory(dir=ROOT/'tmp',prefix='vq149-') as tmp:
    work=Path(tmp).resolve()
    for k in [entry,index,lab+'b_models.py',gate+'model.pt',gate+'probe.npz']:put(k,a[k])
    assert digest(ROOT/entry)==sha(a[entry]) and digest(ROOT/lab/'b_models.py')==sha(a[lab+'b_models.py'])
    for row in json.loads(a[index])['records']:
        k=row['source']['path']
        assert sha(a[k])==row['source']['sha256']
        put(k,a[k])
    cmd,=re.findall('^'+chr(96)*3+r'powershell\n(.*?)\n'+chr(96)*3,page,re.S|re.M)
    assert cmd=='python -X utf8 '+entry+' --group evaluation --case 1'
    example=json.loads(launch(entry,'--group','evaluation','--case','1'))
    assert example['verified_report_files']==9 and example['saved_check_count']==121
    case=example['saved_case']
    assert [case[k] for k in ['gaussian_moment_distance','paired_feature_mse','conditional_success']]==[0,4,0]
    put(check,(ROOT/check).read_bytes())
    # The historic answer checker logs an input digest without parsing that file.
    # Supply this lesson at its expected location and retain the new identity.
    put(q['sources'][2]['path'],(ROOT/PAGE).read_bytes())
    launch(check)
    fresh=read(work/'research/latent-image-answers-check-v1.json')
    assert fresh['sources'][-1]['sha256']==digest(ROOT/PAGE)
    assert fresh['passed'] and fresh['check_count']==9 and all(r['passed'] for r in fresh['checks'])
    assert fresh['checks'][:6]==q['checks'][:6]
    put(script,(ROOT/script).read_bytes())
    actual=json.loads(launch(script))
    assert actual==read(theme/'vq-positions.json')
assert not work.exists()
assert public[dirs[0]+'vq-codes.png']==a[dirs[0]+'vq-codes.png']
codes=np.array(actual['grids'])
assert codes.shape==(2,8,8) and len(np.unique(codes))==18
assert int((codes[0]!=codes[1]).sum())==29
counts=[[int(np.count_nonzero(((codes[0]==k)+2*(codes[1]==k))==t)) for t in range(4)] for k in range(64)]
assert counts[55]==[30,8,8,18]
for route,n in d['parameters'].items():
    record=json.loads(a[review+'latent-gates/G-'+route+'/report.json'])
    assert record['passed'] and record['optimizer_updates']==0 and record['parameters']==n
del a
print('six answers, 121 archived checks, two swaps',flush=True)

r=load(1,'lesson')
base=review+'first-stage/evaluation/'
g=archive(1)
assert public[dirs[1]+'checkpoints.png']==g[dirs[1]+'checkpoints.png']
mats=lab+'results/materials-first-v1/'
recon=0
for split,group in r.items():
    rows=group['rows']
    inputs=np.load(BytesIO(g[mats+split+'.npy']),allow_pickle=False)
    labels=[json.loads(line) for line in g[mats+split+'.jsonl'].splitlines()]
    assert rows==[q['id'] for q in labels] and len(rows)==len(inputs)
    for key,img in group['images'].items():
        if key=='input':images=inputs
        else:
            model,variant=key.split('-')
            stem=base+f'AR-{model}-101/'+split+'-'+variant
            with np.load(BytesIO(g[stem+'.npz']),allow_pickle=False) as npz:
                images=np.rint(np.clip(npz['reconstruction']/2+.5,0,1).transpose(0,2,3,1)*255).astype(np.uint8)
            scores=json.loads(g[stem+'.json'])
            assert [v['id'] for v in scores]==rows
            assert img['scores']==[dict(full=v['mse']['all'],stripe=v['mse']['detail'],accepted=v['accepted']) for v in scores]
            assert sum(v['accepted'] for v in scores)==group['summary'][key]['accepted']
            recon+=len(scores)
        atlas=pixels(public[dirs[1]+img['file']])
        assert len(images)==len(img['slot_sha256'])==len(rows)
        for i,image in enumerate(images):
            y,x=divmod(i,img['cols'])
            assert np.array_equal(image,atlas[32*y:32*(y+1),32*x:32*(x+1)]),(split,key,i)
            assert sha(image.tobytes())==img['slot_sha256'][i]
assert recon==2688
del g
print('reconstructions',recon,flush=True)

all_prior={}
for kind,tasks in [('replay',['gates','first','conditional']),('measures',['steps','repeats','sample']),('eval',['noise'])]:
    base=HERE/('part16-latent-'+kind+'-20261230')
    for task in tasks:
        receipt=base.with_name(base.name+'-'+task+'.json')
        v=read(receipt)
        assert v['released'] and v['driver']==digest(base.with_suffix('.py'))
        all_prior[task]=dict(digest=digest(receipt),archive=v['archive'])
assert len(all_prior)==7
diag=read(theme/'denoising-diagnostics.json')
rec=review+'conditional-diffusion/'
g=archive(2)
for split,group in diag.items():
    key=dirs[3]+split+'.png'
    assert g[key]==public[key]
    for route,block in group.items():
        evaluated=json.loads(g[rec+'evaluation/DE-'+route+'-101/report.json'])['results'][split]
        assert evaluated['ids']==r[split]['rows'] and block['means']==evaluated['mean_over_eight_times']
        for t,vals in zip(block['times'],block['rows'],strict=True):
            scores=evaluated['by_time'][str(t)]['scores']
            assert vals=={k:x['mse'] for k,x in scores.items()}
del g

g=archive(3)
first=review+'first-stage/evaluation/'
rows=list(csv.DictReader(StringIO(public[dirs[1]+'seed-101-202.csv'].decode())))
assert len(rows)==len({(x['route'],x['split'],x['source_id']) for x in rows})==1152
mapped={}
for row in rows:
    for seed in ['101','202']:
        k=first+'AR-'+row['route']+'-'+seed+'/'+row['split']+'-mode.json'
        if k not in mapped:mapped[k]={x['id']:x for x in json.loads(g[k])}
        source=mapped[k][row['source_id']]
        for field in ['nearest','accepted','condition','detail']:
            assert str(source[field])==row[field+'_'+seed]
        assert float(row['rmse_'+seed])==source['rmse']
        assert float(row['source_image_mse_'+seed])==source['mse']['all']
for f in ['denoising.json','ae-training-errors.png']:
    assert g[dirs[2]+f]==public[dirs[2]+f]
stats=load(2,'denoising')
assert stats['seeds']==[101,202,303]
cells=0
for route,blocks in stats['results'].items():
    for split,table in blocks.items():
        for t,group in table.items():
            for field,b in group.items():
                x=b['values']
                assert b['n']==len(x)==3 and math.isclose(statistics.mean(x),b['mean'],abs_tol=1e-12)
                assert math.isclose(statistics.stdev(x),b['sample_sd'],abs_tol=1e-12)
            for name in ['ema','raw']:
                for x,y,z in zip(*[group[name+'_'+k]['values'] for k in ('null','given','gain')],strict=True):
                    assert abs((x-y)-z)<1e-12
                cells+=1
assert cells==216
del g,mapped
c=load(4,'lesson')
steps=load(4,'steps')
g=archive(4)
assert g[dirs[4]+'lesson.json']==public[dirs[4]+'lesson.json']
assert len(c['conditions'])==24 and c['conditions']==steps['conditions']
for obj in c['conditions']:
    assert sha(pixels(public[dirs[4]+obj['id']+'-target.png']).tobytes())==obj['target_sha256']
strip_names=set()
for methods in c['routes'].values():
    for method in methods.values():
        job=method['job']
        report=json.loads(g[rec+'samples/'+job+'/report.json'])
        assert method['planned']==report['completed']==report['planned']==3072
        for col in ['accepted','matched','nearest_match']:
            assert method[col]==sum(v[col] for v in method['cells'].values())
        for row in report['condition_results']:
            k=row['condition']
            cell=method['cells'][k]
            assert all(row[x]==cell[x] for x in ['accepted','matched','coverage','tv'])
            assert cell['support']==len(row['support'])
            name=job+'-'+k+'.png'
            strip_names.add(name)
            assert sha(pixels(public[dirs[4]+name]).tobytes())==cell['strip_sha256']
assert len(strip_names)==576
del g
g=archive(5)
assert g[dirs[4]+'steps.json']==public[dirs[4]+'steps.json']
assert json.loads(g[rec+'sample-steps.json'])['pairs']==steps['pairs']
for pair in steps['pairs']:
    for code,condition in pair['conditions'].items():
        strip_names.update(job+'-'+code+'.png' for job in pair['jobs'])
        for m,values in condition['transitions'].items():
            assert sum(values.values())==128
    for scope,size in [('all',3072),('seen',2304),('holdout',768)]:
        counts0=pair['transitions'] if scope=='all' else pair['split_totals'][scope]
        for metric,v in counts0.items():
            assert sum(v.values())==size
            for direction,num in v.items():
                assert num==sum(o['transitions'][metric][direction] for o in pair['conditions'].values()
                                if scope=='all' or o['split']==scope)
assert len(strip_names)==864 and all(dirs[4]+k in public for k in strip_names)
del g
g=archive(6)
ema={}
for route in ['AE','KL','PIX','VQ']:
    path=rec+'recovery/R-'+route+'-diff/'
    report=json.loads(g[path+'report.json'])
    assert report['passed'] and report['matched_steps']==20 and report['actual_optimizer_updates']==40
    with np.load(BytesIO(g[path+'ema-step8.npz']),allow_pickle=False) as values:
        error=np.abs(values['ema'].astype(np.float64)-values['reset_ema'].astype(np.float64))
        ema[route]=float(error.max())
        assert ema[route]==report['ema_exercise']['maximum_absolute_change'] and ema[route]>0
for archive_row,task in zip(archives,['gates','first','noise','repeats','sample','steps','conditional'],strict=True):
    previous=all_prior[task]['archive']
    assert all(archive_row[k]==v for k,v in previous.items())
assert len(g)>0
del g
figures=read(HERE/'diffusion-pixels-20261227.json')
scores=read(ROOT/'docs/.vitepress/diffusion-scores.json')
summary=read(ROOT/'docs/.vitepress/diffusion-images.json')
assert figures['scores']==summary['scores']==digest(ROOT/'docs/.vitepress/diffusion-scores.json')
assert figures['galleries']==864 and figures['slots']['slots']==3456
selectors=[]
for job,cid in [('S-KL-101-n16-s1-r11','c0s1p0'),('Z-PIX','c0s1p1'),('S-VQ-101-n64-s3-r11','c0s0p0')]:
    i=next(i for i,v in enumerate(c['conditions']) if v['id']==cid)
    selectors.append(dict(start=i*128,file=job+'-'+cid+'.png',rows=scores[job][i*4:i*4+4]))
assert all(len(v['rows'])==4 for v in selectors)
print('paired rows, repeated means and gallery',len(rows),cells,len(strip_names),flush=True)
cases=d
scores=dict(vq=actual,frequencies=counts,ema=ema,selectors=selectors,supplement=digest(ROOT/script),
            diagnostics=digest(ROOT/lab/'b_saved_diagnostics.py'))
extras=dict(pin=pin,archives=archives,assets=assets,prior=all_prior,scores=scores,case=case,recon=recon,
            answer_checks=fresh['checks'][:6],environment=dict(python=platform.python_version(),numpy=np.__version__,torch=str(torch.__version__)),released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
