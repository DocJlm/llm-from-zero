from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/image-diffusion.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from collections import Counter
from tempfile import TemporaryDirectory
import gzip,math,sys,subprocess
from PIL import Image
import numpy as np
from part11_proof import git
from part16_public import public_files

PIN='34fb24331bdde8541b3f02d788848ba13ec8f70d'
theme=ROOT/'docs/.vitepress/theme/data'
base='research/first-edition-review/part16-'
names=['diffusion-oracle','denoising-points','denoising-stripes','cifar-diffusion-assets','cifar-native-sampling']
archives=[]
def load_package(i):
    n=names[i]
    path=f'docs/public/labs/{n}/{n}.zip'
    raw=git(PIN,path)
    assert sha(raw)+'  '+path[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    with ZipFile(BytesIO(raw)) as z:
        keys=z.namelist()
        expected=[1100995,23239633,41037019,4180126,2981361][i]
        assert sum(item.file_size for item in z.infolist())==expected
        assert len(keys)==len(set(keys))==[35,155,149,11,75][i]
        assert all(k.startswith(n+'/') and re.fullmatch('[-a-zA-Z0-9_./]+',k) and '..' not in k for k in keys)
        archives.append(dict(path=path,bytes=len(raw),sha256=sha(raw),entries=len(keys)))
        return {k[len(n)+1:]:z.read(k) for k in keys}

folders=['docs/public/labs/'+k+'/' for k in ('diffusion-oracle','learned-denoising','cifar-chains')]
paths=subprocess.check_output(['git','ls-tree','-r','--name-only',PIN,'--',*folders]).decode().splitlines()
public=dict(public_files(PIN,[k for k in paths if not k.endswith('.zip')]))
assets={k:sha(b) for k,b in public.items()}
assert len(public)==238
orr,training,png=folders
source=HERE/'part16-sampler-replay-20261230.py'
cpu={}
control=read(theme/'adam-control.json')
jobs=read(HERE/'part16-denoising-record/lesson.json')
media=json.loads(public[training+'media.json'])
assert len(media)==len(jobs['samples'])==38
inventory={v['id']:v for v in media}
assert len(inventory)==38
sample_cases=[]
for i,task in enumerate(['oracle','B1','B2']):
    g=load_package(i)
    replay=source.with_name(source.stem+'-'+task+'.json')
    r=read(replay)
    cpu[task]=digest(replay)
    assert r['driver']==digest(source) and r['released'] and r['task']==task
    assert r['inputs']=={k:sha(b) for k,b in g.items()} and r['pin']==PIN
    assert all(archives[i][k]==v for k,v in r['archive'].items())
    if i==0:
        assert r['results']['completed_jobs']==6 and r['results']['output_slots']==12288
        for seed in (11,22):
            key=orr+f'seed-{seed}.png'
            assert g[key]==public[key]
        continue
    root=base+'denoising-record/'
    assert json.loads(g[root+'lesson.json'])==jobs
    assert control[task]==r['results']['control']==json.loads(g[root+'checks/B06-'+task+'/adam-control.json'])
    record=r['results']['report']
    assert record['reset_adam_max_parameter_difference']==control[task]['max_raw_parameter_difference']
    assert record['final_raw_ema_adam_rng_exact'] and record['matched_steps']==20
    for row in jobs['samples']:
        if row['task']!=task:continue
        key=row['id']
        out=root+'outcomes/'+key+'/'
        info=inventory[key]
        number=info['slots']
        assert number==(row['total'] if task=='B1' else 64)
        with np.load(BytesIO(g[out+'samples.npz']),allow_pickle=False) as arrays:
            x=arrays['x0']
            assert len(x)==row['total']
            data=public[training+key+'.f32']
            assert x[:number].astype('<f4').tobytes()==data and sha(data)==info['sha256']
            sample_cases.append(dict(id=key,task=task,model=row['model'],sampler=row['sampler'],seed=row['seed'],
                                     slots=number,total=row['total'],valid=row['valid'],sha256=sha(data)))
            if task=='B2':
                assert public[training+key+'.png']==g[out+'first-64.png']
                raw=public[training+key+'.json']
                assert sha(raw)==info['details_sha256']
                meta=json.loads(raw)
                assert len(meta)==number
                for field in meta[0]:
                    assert arrays[field][:number].tolist()==[v[field] for v in meta],(key,field)
assert len(sample_cases)==38 and sum(v['total'] for v in sample_cases)==57152

g=load_package(3)
src=base+'c-assets/'
dataset=json.loads(g[src+'dataset.json'])
weights=json.loads(g[src+'weights.json'])
assert weights['parameters']==35746307
packed=g[src+'rows.jsonl.gz']
assert sha(packed)==dataset['rows_sha256']
rows=[json.loads(line) for line in gzip.decompress(packed).splitlines()]
assert len(rows)==len({x['id'] for x in rows})==len({x['pixel_sha256'] for x in rows})==60000
splits=Counter(v['split'] for v in rows)
assert splits==dataset['counts']==dict(train=45128,dev=4872,test=10000)
for key,num in splits.items():
    data=g[src+key+'-ids.txt']
    assert sha(data)==dataset['split_ids_sha256'][key]
    assert len(data.splitlines())==num and set(data.decode().splitlines())=={v['id'] for v in rows if v['split']==key}
del rows
structure='labs/108-image-diffusion/results/c-library-first-v1/model-structure.json'
source_structure=g[structure]
g=load_package(4)
assert g[structure]==source_structure
native=base+'c-native/'
lesson=json.loads(g[native+'lesson.json'])
assert lesson==read(ROOT/native/'lesson.json')
snap=read(theme/'cifar-observations.json')
snippet,=re.findall('^'+chr(96)*3+r'python\n(.*?)\n'+chr(96)*3,page,re.M|re.S)
with TemporaryDirectory(dir=ROOT/'tmp') as folder:
    start=native+'samples/C02-ddim100/slot-00/'
    dest=Path(folder)/start
    dest.mkdir(parents=True)
    for name in ['trace.json','states.npz']:(dest/name).write_bytes(g[start+name])
    lines=subprocess.check_output([sys.executable,'-B','-X','utf8','-c',snippet],cwd=folder,timeout=60).decode().splitlines()
    assert lines==['809 799 True','799 789 False']
assert not Path(folder).exists()
frames={}
calls=0
initial={}
for route,step in [('ddpm1000',1),('ddim100',10),('ddim50',20)]:
    for slot,row in enumerate(lesson['routes'][route]):
        path=native+f'samples/C02-{route}/slot-{slot:02d}/'
        report=json.loads(g[path+'report.json'])
        assert all(sha(g[path+k])==v for k,v in report['files'].items())
        trace=json.loads(g[path+'trace.json'])
        times=list(range(999,-1,-step))
        assert [v['t'] for v in trace]==times and [v['target'] for v in trace]==times[1:]+[-1]
        calls+=len(times)
        assert report['model_calls']==len(times) and report['seed']==row['seed']
        assert row['times']==[999,799,599,399,199,step-1]
        lookup={r['target']:r['state_sha256'] for r in trace}
        with np.load(BytesIO(g[path+'states.npz']),allow_pickle=False) as arr:
            assert sha(arr['initial'].tobytes())==row['initial_sha256']==report['initial_sha256']
            assert initial.setdefault(slot,row['initial_sha256'])==row['initial_sha256']
            for name,detail in row['frames'].items():
                x=arr[name]
                code=sha(x.tobytes())
                if name=='final':assert code==lookup[-1]==report['raw_sha256']
                elif name=='state_999':assert code==report['initial_sha256']
                elif name.startswith('state_'):assert code==lookup[int(name[6:])]
                assert snap['routes'][route][slot][name]==code[:12]
                pixels=np.rint(np.clip(x[0]/2+.5,0,1).transpose(1,2,0)*255).astype(np.uint8)
                with Image.open(BytesIO(public[png+detail['file']])) as image:actual=image.convert('RGB').tobytes()
                assert pixels.tobytes()==actual and sha(actual)==detail['pixel_sha256']
                frames[detail['file']]=[name,code[:12],sha(actual)]
assert len(frames)==156 and calls==4600 and len(initial)==4

d=read(theme/'image-diffusion-examples.json')
external={}
evidence=[]
for r in d['sources']:
    k=r['path']
    data=git(PIN,k)
    assert sha(data)==r['sha256'] and len(data)==r['bytes']
    external[k]=sha(data)
    evidence.append(json.loads(data))
assert len(external)==11 and evidence[10]['passed'] and len(evidence[10]['checks'])==40
for c in evidence[10]['checks']:
    assert c['passed']
assert d['forward_reference']==evidence[0]['actual'] and d['covariance_reference']==evidence[1]['actual']
assert len(d['decoder_reference'])==256 and evidence[2]['actual']['bins']==d['decoder_reference']
assert evidence[4]==json.loads(source_structure)
u=d['unet']
assert u['trace']==evidence[4]['trace'] and u['skips']==evidence[3]['skips_pushed']
for k in ('parameters','parameter_tensors','attentions','parameters_by_stage'):assert u[k]==evidence[3][k]
assert sum(math.prod(v['shape_HWC']) for v in u['skips'])==618496
assert all(evidence[5][k]==v for k,v in d['schedules'].items())
assert evidence[6]['scalar_updates']==d['sampler_reference']
assert all(evidence[7][k]==v for k,v in d['evaluation_reference'].items())
assert evidence[8]['memory_formulas']==d['resource_reference']
def cdf(t):return (1+math.erf(t/math.sqrt(2)))/2
mass=[]
for idx,row in enumerate(d['decoder_reference']):
    left=0 if idx==0 else cdf((2*idx-1)/255-1)
    right=1 if idx==255 else cdf((2*idx+1)/255-1)
    assert row['pixel']==idx and abs(row['probability']-(right-left))<1e-13
    mass.append(right-left)
assert abs(sum(mass)-1)<1e-13
for row in d['posterior_reference']:
    x=row['observation']
    plus,minus=[math.exp(-.5*((x-.8*m)/.6)**2) for m in [1,-1]]
    p=plus/(plus+minus)
    assert abs(p-row['p_plus_one'])<1e-12
    assert abs((x-.8*(2*p-1))/.6-row['noise_conditional_mean'])<1e-12
    assert abs(p*(1-p)*(1.6/.6)**2-row['minimum_noise_MSE'])<1e-12
cases=d
scores=dict(samples=sample_cases,frames=frames,adam=control,calls=calls,example=lines,splits=splits)
extras=dict(pin=PIN,archives=archives,assets=assets,external=external,cpu=cpu,scores=scores,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
