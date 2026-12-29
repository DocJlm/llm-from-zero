from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/image-text-alignment.md'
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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/99-image-text-alignment/',NAME+'/research/build-alignment-',NAME+'/research/alignment-reference-checks-v1.json',NAME+'/research/first-edition-review/part16-vision-record/',NAME+'/docs/public/labs/vision-input-previews/'))}
sources={k:sha(b) for k,b in files.items()}

import numpy as np
from contextlib import redirect_stdout
from io import StringIO
base='labs/99-image-text-alignment/'
vr='research/first-edition-review/part16-vision-record/'
cpu=HERE/'part16-vision-replay-20261230.json'
prior=read(cpu)
assert prior['archive']==archive and prior['released'] and prior['driver']==digest(cpu.with_suffix('.py'))
def get(k):return json.loads(files[base+k+'.json'])
d=read(ROOT/'docs/.vitepress/theme/data/alignment-examples.json')
cases=d['cases']
def close(a,b):
    assert np.shape(a)==np.shape(b)
    np.testing.assert_allclose(a,b,atol=1e-10,rtol=1e-9,strict=False,equal_nan=False)
def unit(x):
    norms=np.hypot.reduce(x,axis=1)
    return x/norms[:,None],norms
def norm_exp(z,mask,axis):
    masked=np.where(mask,z,-np.inf)
    den=np.logaddexp.reduce(masked,axis=axis,keepdims=True)
    return np.exp(masked-den),den.squeeze(axis)
def logistic(x):return np.exp(-np.logaddexp(0.,-x))
def objective(z):
    nr,nc=z.shape
    p,r=norm_exp(z,valid,1)
    q,c=norm_exp(z,valid,0)
    if mode=='sigmoid':
        return np.where(valid,np.logaddexp(0.,np.where(pos,-z,z)),0.).sum()/nr,valid*(logistic(z)-pos)/nr
    if mode=='clip_mass':
        a,rr=norm_exp(z,pos,1)
        b,cc=norm_exp(z,pos,0)
    else:
        assert mode in ('clip_single','clip_mean')
        a,b=pos/pos.sum(axis=1,keepdims=True),pos/pos.sum(axis=0,keepdims=True)
        rr,cc=(a*z).sum(axis=1),(b*z).sum(axis=0)
    return ((r-rr).mean()+(c-cc).mean())/2,((p-a)/nr+(q-b)/nc)/2
def pull(du,u,norms):
    return (du-u*np.sum(du*u,axis=1,keepdims=True))/norms[:,None]
def labels(pairs):
    return np.array([[[i,j] in pairs for j in tids] for i in iids],bool)

counts=dict(completed=0,rejected=0,training=0,blocks=0,pairs=0,finite_differences=0)
rows=get('cases')['cases']
assert len({r['case_id'] for r in rows})==len(rows)==65
for row in rows:
    sid=row['case_id']
    t=get('results/development-v1/cases/'+sid+'/trace')
    assert t['case_id']==sid and t['status']==row['expected_status']
    if t['status']=='rejected':
        counts['rejected']+=1
        continue
    counts['completed']+=1
    assert t['parameters']=={k:row[k] for k in ('objective','scale','bias','block_shape')}
    sample=json.loads(files[base+row['input']])
    mode,scale,bias=row['objective'],row['scale'],row['bias']
    iids,tids=([x['id'] for x in sample[k]] for k in ('images','texts'))
    X,Y=(np.array([x['vector'] for x in sample[k]],float) for k in ('images','texts'))
    U,n=unit(X)
    V,m=unit(Y)
    pos=labels(sample['positives'])
    valid=~labels(sample['ignored_pairs'])
    cos=U@V.T
    z=scale*cos+bias
    p,r=norm_exp(z,valid,1)
    q,c=norm_exp(z,valid,0)
    counts['pairs']+=z.size
    fields=dict(cosine=cos,logits=z,positive=pos,valid=valid,ignored=~valid,
                row_lse=r,column_lse=c,row_probability=p,column_probability=q,
                sigmoid_probability=logistic(z),image_unit=U,text_unit=V,image_norms=n,text_norms=m)
    if mode!='retrieval':
        counts['training']+=1
        loss,g=objective(z)
        du,dv=scale*g@V,scale*g.T@U
        grads=dict(scale=(g*cos).sum(),log_scale=scale*(g*cos).sum(),bias=g.sum(),
                   logits=g,image_unit=du,text_unit=dv,image_raw=pull(du,U,n),text_raw=pull(dv,V,m))
        if sid in ('C03','M01','M02','S03'):
            for target,k in [(X,'image_raw'),(Y,'text_raw')]:
                for index in np.ndindex(target.shape):
                    old=target[index]
                    def perturb(h):
                        target[index]=old+h
                        return objective(scale*unit(X)[0]@unit(Y)[0].T+bias)[0]
                    numeric=(perturb(1e-5)-perturb(-1e-5))/2e-5
                    target[index]=old
                    assert abs(numeric-grads[k][index])<1e-8
                    counts['finite_differences']+=1
    for a in (t['full'],t['blocked']):
        assert (a['image_ids'],a['text_ids'])==(iids,tids)
        for k,x in fields.items():close(x,a[k])
        if mode=='retrieval':assert a['loss'] is a['gradient'] is None
        else:
            close(a['loss'],loss)
            for k,x in grads.items():close(x,a['gradient'][k])
    hit=np.zeros_like(z,dtype=int)
    blocks=t['blocked']['blocks']
    assert len(blocks)==t['block_execution']['blocks']
    for b in blocks:
        i,j=map(lambda k:slice(*b[k+'_range']),('row','column'))
        assert iids[i]==b['image_ids'] and tids[j]==b['text_ids']
        hit[i,j]+=1
        assert b['pairs']==z[i,j].size and b['positives']==pos[i,j].sum() and b['valid']==valid[i,j].sum()
        if mode!='retrieval':close(g[i,j],b['logit_gradient'])
        counts['blocks']+=1
    assert hit.tolist()==t['blocked']['coverage'] and (hit==1).all()
    if mode!='retrieval':close(sum(b['loss_contribution'] for b in blocks),loss)
    if sid in cases:
        shown=cases[sid]
        for k in ('input','source'):
            ref=shown[k]
            assert sources[ref['path']]==ref['sha256']
        assert shown['full']==t['full'] and shown['parameters']==t['parameters']
        assert shown['blocks']==blocks and shown['coverage']==hit.tolist()
assert len(cases)==12 and counts['training']==30
for k in ('completed','rejected'):assert counts[k]==prior['labs']['99'][k]
print(counts)

code,=re.findall(r'```python\n([^\x60]*)```',page)
buf=StringIO()
with redirect_stdout(buf):exec(code,{})
c03=cases['C03']['full']
close(float(buf.getvalue()),c03['loss'])
assert c03['text_ids']==['t2','t0','t1']
cmd='python run.py --output results/my-c03 --case C03'
assert cmd in page
with TemporaryDirectory(dir=ROOT,prefix='align-c03-') as temp:
    work=Path(temp)
    for k,b in files.items():
        if k.startswith((base,'research/build-alignment-','research/alignment-reference-checks-v1.json')) and '/results/' not in k:
            file=work/k
            file.parent.mkdir(exist_ok=True,parents=True)
            file.write_bytes(b)
    subprocess.run([sys.executable,'-B','-X','utf8',*cmd.split()[1:]],cwd=work/base,check=True)
    fresh=read(work/base/'results/my-c03/cases/C03/trace.json')
    assert fresh['full']==c03
assert not work.exists()

from PIL import Image
align=json.loads(files[vr+'alignment.json'])
assert sha(files[vr+'alignment.json'])==digest(ROOT/vr/'alignment.json')
assets={}
for item in d['materials']:
    target=item['published_copy']
    assert target['sha256']==sources[item['original']['path']]==digest(ROOT/target['path'])
    assets[target['path']]=target['sha256']
images=[v['id'] for v in align['images']]
texts=[v['id'] for v in align['captions']]
pairs={(p['image_id'],p['caption_id']) for p in get('real-model-inputs/dataset')['positive_pairs']}
assert pairs=={(v['id'],'text_'+v['concept']) for v in align['images']}
for image in align['images']:
    for kind in ('original','clip','siglip'):
        filename=image['id']+'.png'
        k='docs/public/labs/vision-input-previews/'+kind+'/'+filename
        assert sources[k]==digest(ROOT/k)
        assets[k]=sources[k]
        if kind=='original':assert files[k]==files[base+'real-model-inputs/images/'+filename]
        with Image.open(BytesIO(files[k])) as im:
            im.load()
            assert im.size==((image['width'],image['height']) if kind=='original' else (224,224))
assert len(assets)==42
summaries={}
for model in ('clip','siglip'):
    table=align['models'][model]
    meta=json.loads(files[vr+model+'/score-check.json'])
    assert images==meta['image_ids'] and texts==meta['caption_ids']
    with np.load(BytesIO(files[vr+model+'/cpu-arrays.npz']),allow_pickle=False) as ar:
        u,v=(unit(ar[k].astype(float))[0] for k in ('raw_image','raw_text'))
        scores=u@v.T*meta['multiplier']+meta['bias']
        np.testing.assert_allclose(scores,ar['logits'],atol=meta['atol'],rtol=meta['rtol'])
        assert ar['logits'].tolist()==table['scores']
        def prob(s):
            return logistic(s) if model=='siglip' else np.exp(s-np.logaddexp.reduce(s,axis=1,keepdims=True))
        for x,y in [(prob(scores),table['probabilities']),
                    (prob(np.column_stack([scores,scores[:,0]]))[:,0],table['duplicate_red_circle'])]:
            np.testing.assert_allclose(x,y,atol=1e-5,rtol=1e-4)
        scores=ar['logits']
    summaries[model]={}
    for by_text in (True,False):
        queries,targets,matrix=(texts,images,scores.T) if by_text else (images,texts,scores)
        direction='text_to_image' if by_text else 'image_to_text'
        ranks=[[targets[j] for j in sorted(range(len(targets)),key=lambda j:(-float(row[j]),targets[j]))] for row in matrix]
        assert ranks==table['text_ranks' if by_text else 'image_ranks']
        result={}
        for k in ((1,2,4) if by_text else (1,3)):
            counts_k=[sum(((t,q) if by_text else (q,t)) in pairs for t in rank[:k]) for q,rank in zip(queries,ranks,strict=True)]
            result[str(k)]=dict(queries_hit=sum(x>0 for x in counts_k),queries=len(queries),
                                positives_covered=sum(counts_k),positives=len(pairs))
        assert prior['scores'][model][direction]==result
        summaries[model][direction]=result
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(cpu),counts=counts,c03_loss=float(buf.getvalue()),
            assets=assets,scores=align,metrics=summaries,numpy=np.__version__,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
