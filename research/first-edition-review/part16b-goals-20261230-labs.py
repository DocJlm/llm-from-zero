from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/visual-sequences.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='e69af488fd279aabfb754b76b01ba0d296512c6b'
NAME='vision-alignment'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==3785619 and len(names)==len(set(names))==747 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==11659994
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/98-visual-sequence/',NAME+'/research/first-edition-review/part16-vision-record/vit/'))}
sources={k:sha(b) for k,b in files.items()}

import math
import numpy as np
from collections import Counter
base='labs/98-visual-sequence/'
r=base+'results/reference-v1/'
vr='research/first-edition-review/part16-vision-record/vit/'
def get(k):return json.loads(files[base+k+'.json'])
def trace(sid):return json.loads(files[r+'cases/'+sid+'/trace.json'])
obs=json.loads(files[vr+'observations.json'])
def export_rows(rows):
    out={}
    for item in rows:
        h,w=item['height'],item['width']
        n=h*w//256
        assert h%16==w%16==0 and item['length']==1+n
        layers={}
        for k,target in [('attention_0','1'),('attention_11','12')]:
            v=item['attention'][k]
            probs=v['head_0_cls_to_patches']
            assert len(probs)==n and all(0<=x<=1 for x in probs)
            self_weight=v['head_0_cls_self']
            assert abs(self_weight+sum(probs)-1)<2e-6
            layers[target]=[round(self_weight,10),*[round(p,10) for p in probs]]
        out[item['name']]=dict(rows=h//16,cols=w//16,layers=layers)
    return out

receipt=HERE/'part16-vision-replay-20261230.json'
cpu=read(receipt)
assert cpu['archive']==archive and cpu['driver']==digest(receipt.with_suffix('.py')) and cpu['released']
report=json.loads(files[r+'report.json'])
assert cpu['labs']['98']['reference']==sources[r+'report.json']
dataset=read(ROOT/'docs/.vitepress/theme/data/visual-sequence-examples.json')
original=git(PIN,dataset['report']['path'])
assert len(original)==dataset['report']['bytes'] and sha(original)==dataset['report']['sha256']
prior=json.loads(original)
assert {k for k in prior if prior[k]!=report[k]}=={'supplementary','artifacts'}
left,right=[next(item for item in row['artifacts'] if item['path']=='supplementary.json') for row in (prior,report)]
author=git(PIN,r+'supplementary.json')
assert sha(author)==left['sha256'] and sha(files[r+'supplementary.json'])==right['sha256']
def clean(b):
    # The reader ZIP redacts the local Windows account in failure traces.
    return re.sub(rb'(Users\\\\)[^\\\r\n]+(\\\\AppData)',rb'\g<1>___\g<2>',b)
assert clean(author)==files[r+'supplementary.json']
assert clean(original).replace(left['sha256'].encode(),right['sha256'].encode())==files[r+'report.json']
for item in report['artifacts']:
    name=r+item['path']
    assert len(files[name])==item['bytes'] and sha(files[name])==item['sha256']
inventory=Counter()
for case in get('cases'):
    name=case['case_id']
    row=trace(name)
    assert json.loads(files[r+'cases/'+name+'/evaluation.json'])['passed']
    inventory[row['status']]+=1
    for part in row.get('arrays',[]):
        value=row
        for k in part['source_field']:value=value[k]
        arr=np.array(value,dtype=part['dtype'])
        assert list(arr.shape)==part['shape'] and part['dtype']=='<f8'
        assert arr.tobytes()==files[r+'cases/'+name+'/'+part['path']] and sha(arr.tobytes())==part['sha256']
        inventory['arrays']+=1
assert inventory['completed']==43 and inventory['rejected']==20 and inventory['arrays']==75

# Compare each number used by the three existing interactive views to the saved trace.
def close(x,y):np.testing.assert_allclose(x,y,atol=2e-10,rtol=1e-10)
w=get('weights')
def linear(z,spec):return z@np.array(spec['weight'])+spec['bias']
def norm(z,spec):
    centered=z-z.mean(axis=-1,keepdims=True)
    return centered/np.sqrt(np.mean(centered**2,axis=-1,keepdims=True)+1e-6)*spec['scale']+spec['bias']
def coord(j,m,n):return j*(m-1)/(n-1) if n>1 else (m-1)/2
for mode in ('patch','position','attention'):
    for example in dataset[mode]:
        sid=example['id']
        src=example['source']
        assert src['sha256']==sources[src['path']] and src['bytes']==len(files[src['path']])
        row=trace(sid)
        params=next(v['params'] for v in get('cases') if v['case_id']==sid)
        if mode=='position':
            bank=get('positions')[params['bank']]
            h,width=params['target']
            assert row['grid']==example['grid'] and row['cls']==bank['cls']==example['cls']
            g=np.array(bank['grid'])
            for y in range(h):
                for x in range(width):
                    old_y,old_x=coord(y,len(g),h),coord(x,len(g[0]),width)
                    line=sum(g[i,j]*max(0,1-abs(i-old_y))*max(0,1-abs(j-old_x))
                             for i in range(len(g)) for j in range(len(g[0])))
                    close(line,row['grid'][y][x])
                    inventory['positions']+=1
            continue
        for image,shown in zip(row['images'],example['images'],strict=True):
            for k in shown:
                if k!='layers':assert shown[k]==image[k],(sid,k)
            if mode=='patch':
                canvas=np.array(image['canvas_pixels'])
                valid=np.array(image['pixel_valid'])
                projection=w['projections'][params['projection']]
                kernel=np.array(projection['weight']).reshape(2,2,3,4)
                for i,(left,top,right,bottom) in enumerate(image['patch_boxes']):
                    patch=canvas[top:bottom,left:right]
                    fraction=valid[top:bottom,left:right].mean()
                    assert fraction==image['coverage'][i] and bool(fraction)==image['patch_valid'][i]
                    close(patch.flatten(),image['patches'][i])
                    vector=linear(patch.flatten(),projection)
                    close(np.einsum('yxc,yxcd->d',patch,kernel)+projection['bias'],vector)
                    close(vector,image['projection'][i])
                    inventory['blocks']+=1
                continue
            net=w['encoder']
            z=np.array(image['content'])+np.array(image['positions'])
            close(z,image['sequence'])
            valid=np.array(image['sequence_valid'])
            mask=np.broadcast_to(valid,(len(z),len(z))).copy()
            if params['encoder']['mask']=='all':mask[:]=True
            if params['encoder']['causal']:mask=np.tril(mask)
            for layer,actual,shown_heads in zip(net['layers'],image['encoder'],shown['layers'],strict=True):
                u=norm(z,layer['norm1'])
                close(u,actual['norm1'])
                q,k,v=[linear(u,layer[name]) for name in ('q','k','v')]
                outputs=[]
                for i,(head,shown_head) in enumerate(zip(actual['heads'],shown_heads,strict=True)):
                    assert all(shown_head[f]==head[f] for f in ('scores','allowed','probabilities'))
                    part=slice(i*2,i*2+2)
                    logits=q[:,part]@k[:,part].T/math.sqrt(2)
                    close(logits,head['scores'])
                    assert mask.tolist()==head['allowed']
                    logits[~mask]=-np.inf
                    exp=np.exp(logits-np.max(logits,axis=1,keepdims=True))
                    probabilities=exp/exp.sum(axis=1,keepdims=True)
                    close(probabilities,head['probabilities'])
                    out=probabilities@v[:,part]
                    close(out,head['values'])
                    outputs.append(out)
                    inventory['head_matrices']+=1
                    inventory['matrix_entries']+=int(mask.size)
                u=z+linear(np.concatenate(outputs,axis=1),layer['out'])
                close(u,actual['residual1'])
                m=linear(norm(u,layer['norm2']),layer['mlp1'])
                activated=m*.5*(1+np.vectorize(math.erf)(m/math.sqrt(2)))
                z=u+linear(activated,layer['mlp2'])
                close(z,actual['residual2'])
            z=norm(z,net['final_norm'])
            close(z,image['encoded'])
            close(z[0],image['pooled'])
            close(linear(z[0],net['classifier']),image['logits'])
            inventory['encoded_images']+=1

script,=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.S|re.M)
rgb=np.array(get('fixtures/base')['images'],dtype='<f8')
env=dict(image=rgb)
exec(script,env)
ex=trace('E02')['images'][0]
assert np.array_equal(env['patches'][0],ex['patches'])
assert rgb.reshape(6,12)[0,::3].tolist()==[1,2,3,4] and env['patches'][0,0,::3].tolist()==[1,2,7,8]
for vec in (ex['sequence'][0],ex['encoder'][0]['residual1'][0],ex['encoder'][0]['residual2'][0],ex['encoded'][0]):
    assert ','.join(format(v,'.6f') for v in vec) in page.replace('−','-')
def params(p,d,m,n,l,k):
    return n*(4*d*d+2*d*m+9*d+m)+p*p*3*d+d+d+l*d+2*d+d*k+k
assert params(2,4,8,2,7,3)==451 and params(16,768,3072,12,197,1000)==86567656
assert (785-197)*768==451584 and [12*4*length**2 for length in (197,785)]==[1862832,29578800]
with TemporaryDirectory(dir=ROOT,prefix='e02-') as tmp:
    work=Path(tmp).resolve(strict=True)
    for k,b in files.items():
        if not k.startswith(base) or k.startswith(r):continue
        p=work/k
        assert p.resolve().is_relative_to(work)
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(b)
    directory=base+'results/my-e02'
    call=subprocess.run([sys.executable,'-B','-X','utf8',base+'run.py','--case','E02','--output',directory],
                        cwd=work,capture_output=True,encoding='utf8',timeout=120)
    assert not call.returncode,(call.stdout+call.stderr)[-420:]
    single=read(work/directory/'report.json')
    assert single['case_count']==single['cases_passed']==1 and not single['full_matrix']
    for leaf in ('trace.json','evaluation.json','image-0-encoded.f64le','image-0-logits.f64le'):
        assert digest(work/directory/'cases/E02'/leaf)==sources[r+'cases/E02/'+leaf]
assert not work.exists()

cases=export_rows(obs['rows'])
assert cases==read(ROOT/'docs/.vitepress/theme/data/vit-patch-grid.json')
observed={}
for entry in obs['rows']:
    key=entry['name']
    info=cases[key]
    assert info['rows']*info['cols']+1==entry['length']
    assert max(a['max_row_sum_error'] for a in entry['attention'].values())<2e-6
    if key in ['grid-224x224','grid-neutral-patch-r6-c6']:
        raw=files[vr+key+'-head0.npz']
        # observations identifies the full probe export, not the five-array reader subset.
        assert sha(raw)!=entry['npz_sha256'] and raw==git(PIN,vr+key+'-head0.npz')
        if key=='grid-224x224':
            baseline=json.loads(files[vr+'baseline.json'])['outputs']
            with ZipFile(BytesIO(raw)) as subset:
                for leaf in ('pixels.npy','cls.npy','logits.npy'):
                    item=baseline['224x224-'+leaf]
                    assert sha(subset.read(leaf))==item['sha256'] and len(subset.read(leaf))==item['bytes']
        with np.load(BytesIO(raw),allow_pickle=False) as pack:
            arrays={k:pack[k] for k in pack.files}
        assert sha(arrays['pixels'].tobytes())==entry['pixels_sha256']
        assert np.argsort(-arrays['logits'][0])[:5].tolist()==entry['top5_ids']
        for i,k in (('1','attention_first_head0'),('12','attention_last_head0')):
            assert arrays[k].shape==(197,197)
            close(arrays[k][0].astype(np.float64),info['layers'][i])
            np.testing.assert_allclose(arrays[k].sum(axis=1),1,atol=2e-6,rtol=0)
        observed[key]=arrays
before=observed['grid-224x224']
after=observed['grid-neutral-patch-r6-c6']
changed=before['pixels'].copy()
changed[:,:,96:112,96:112]=0
assert np.array_equal(changed,after['pixels']) and not np.array_equal(changed,before['pixels'])
change=next(i['change'] for i in obs['rows'] if 'change' in i)
for k,field in [('cls','cls_max_abs'),('logits','logit_max_abs')]:
    assert float(np.max(np.abs(before[k]-after[k])))==change[field]
assert change['patch']==[6,6] and round(change['cls_max_abs'],5)==.07544 and round(change['logit_max_abs'],5)==.06303
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(receipt),history=sha(original),arrays=dict(inventory),
            intervention=change,scores={k:dataset[k] for k in ('patch','position','attention')})
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
