from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/visual-language-connectors.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='36bd2a4c87feda030e671ea835da03c16274c605'
NAME='vision-language'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==8426115 and len(names)==len(set(names))==1161 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==17481340
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/100-visual-language-connectors/',NAME+'/research/first-edition-review/part16-connector-record/llava/'))}
sources={k:sha(b) for k,b in files.items()}

import math
import numpy as np
base='labs/100-visual-language-connectors/'
vr='research/first-edition-review/part16-connector-record/llava/'
def get(k):return json.loads(files[base+k+'.json'])
cpu=HERE/'part16-connector-replay-20261230.json'
prior=read(cpu)
assert prior['archive']==archive and prior['released'] and prior['driver']==digest(cpu.with_suffix('.py'))
d=read(ROOT/'docs/.vitepress/theme/data/connector-examples.json')
cases=d['cases']
assert len(cases)==32 and d['source_report']['sha256']==sources[d['source_report']['path']]
def close(a,b):
    assert np.shape(a)==np.shape(b)
    np.testing.assert_allclose(a,b,atol=1e-10,rtol=1e-9,equal_nan=False)

counts=dict(completed=0,rejected=0,mask_cells=0,logits=0,gate_differences=0,targets=0)
rows=get('cases')['cases']
assert len({r['case_id'] for r in rows})==len(rows)==66
for row in rows:
    sid=row['case_id']
    t=get('results/development-v1/cases/'+sid+'/trace')
    assert t['status']==row['expected_status'] and sid==t['case_id']
    if t['status']=='rejected':
        counts['rejected']+=1
        continue
    counts['completed']+=1
    x=json.loads(files[base+row['input']])['data']
    a=t['result']
    kind=t['route']
    if sid in cases:
        c=cases[sid]
        assert (c['input'],c['route'],c['result'])==(x,kind,a)
        assert c['source']['sha256']==sources[c['source']['path']] and c['input_identity']==t['input']
    if kind=='projection':
        w=np.array(x['weight'])
        close(np.array(x['features'])@w+x['bias'],a['output'])
        assert w.size+w.shape[1]==a['parameter_count']
    elif kind=='chain':
        u,w,f,target=(x[k] for k in ('x','w','a','target'))
        err=u*w*f-target
        close(err*err/2,a['loss'])
        assert a['mathematical_derivatives']==dict(x=err*w*f,w=err*u*f,a=err*u*w)
    elif kind=='qformer_mask':
        v=np.array(x['values'])
        q=x['query_count']
        i,j=np.indices((len(v),len(v)))
        mask=dict(itc=(i<q)==(j<q),itm=i>=0,itg=(j<q)|(j<=i))[x['mode']]
        w=mask/mask.sum(axis=1,keepdims=True)
        assert mask.tolist()==a['mask']
        close(w,a['weights'])
        close(w@v,a['output'])
        counts['mask_cells']+=mask.size
    elif kind=='resampler':
        q=np.array(x['queries'])
        kv=np.array(x['features']+(x['queries'] if x['include_latents'] else []))
        z=q@kv.T/math.sqrt(q.shape[1])
        e=np.exp(z-z.max(axis=1,keepdims=True))
        p=e/e.sum(axis=1,keepdims=True)
        close(kv,a['kv'])
        close(z,a['scores'])
        close(p,a['probabilities'])
        close(p@kv,a['attention'])
        close(q+p@kv,a['output'])
        counts['logits']+=z.size
    elif kind=='gates':
        def forward(d):
            u=d['x']+math.tanh(d['alpha_cross'])*d['theta_cross']*d['v']
            h=u*(1+math.tanh(d['alpha_ffw'])*d['theta_ffw'])
            return u,h,h*d['a'],(h*d['a']-d['target'])**2/2
        close(forward(x),[a[k] for k in ('u','h','y','loss')])
        for k,g in a['gradients'].items():
            def loss(h):return forward({**x,k:x[k]+h})[-1]
            close(x[k]-x['learning_rate']*g,a['after'][k])
            assert abs((loss(1e-5)-loss(-1e-5))/2e-5-g)<1e-6
            counts['gate_differences']+=1
    elif kind=='media_memory':
        images=x['images']
        phi=[]
        for i in range(x['length']):
            n=sum(r['before']<=i for r in images)
            phi.append(n if x['policy']=='previous' else (n+1 if n<len(images) else 0))
        assert phi==a['phi'] and [[p==j+1 for j in range(len(images))] for p in phi]==a['cross_mask']
        history=np.tri(len(phi))
        assert history.astype(bool).tolist()==a['self_mask']
        direct=[images[p-1]['value'] if p else 0 for p in phi]
        close(direct,a['direct_values'])
        close(history@direct/np.arange(1,len(phi)+1),a['history_values'])
    elif kind in ('decoder_labels','seq2seq_labels'):
        offset=int(kind=='decoder_labels')
        if offset:
            labels=[v['token_id'] if v['role']=='target' else -100 for v in x['tokens']]
            valid=np.array([v['role']!='padding' for v in x['tokens']])
            assert valid.tolist()==a['valid']
            assert np.tril(valid[:,None]&valid[None,:]).tolist()==a['self_mask']
        else:
            labels=[v if v is not None else -100 for v in x['labels']]
            assert [x['decoder_start_id']]+[v if v!=-100 else x['pad_id'] for v in labels[:-1]]==a['decoder_input_ids']
            valid=np.array([v['role']!='padding' for v in x['encoder_tokens']])
            assert (valid[:,None]&valid[None,:]).tolist()==a['encoder_mask']
        assert labels==a['labels']
        pairs=[(j-offset,j,v) for j,v in enumerate(labels) if v!=-100]
        assert a['targets']==[dict(logit_position=i,target_position=j,target_id=v) for i,j,v in pairs]
        assert len(pairs)==a['target_count']
        counts['targets']+=len(pairs)
        z=np.array(x['logits'],float)
        grad=np.zeros_like(z)
        losses=[]
        for h,(i,j,v) in enumerate(pairs):
            den=np.logaddexp.reduce(z[i])
            losses.append(den-z[i,v])
            grad[i]=np.exp(z[i]-den)
            close(grad[i],a['probabilities'][h])
            grad[i,v]-=1
        close(losses,a['per_target_loss'])
        close(np.mean(losses),a['loss'])
        close(grad/len(pairs),a['grad_logits'])
    else:
        assert kind=='weighted_loss'
        sums=x['loss_sums']
        n=sum(x['target_counts'])
        close(sum(sums)/n,a['global_mean'])
        close(len(sums)*np.array(sums)/n,a['per_rank_scaled_loss'])
        close(np.mean(a['per_rank_scaled_loss']),a['ddp_mean_scaled'])
print(counts)

autograd=get('results/autograd-v1/cases/C01/trace')
assert autograd['eval_only']['grad_a']==138 and autograd['frozen']['grad_a'] is None
assert all(autograd[k]['grad_w'] is None for k in ('no_grad','detach'))
# Give the training fragment a one-dimensional fixture with the C01 values.
import torch
linear=lambda:torch.nn.Linear(1,1,bias=False,dtype=torch.float64)
vision,connector,language=linear(),linear(),linear()
with torch.no_grad():
    for layer,value in zip([vision,connector,language],[1,2,5]):layer.weight.fill_(value)
pixels=torch.tensor([[3.]],dtype=torch.float64)
labels=torch.tensor([[7.]],dtype=torch.float64)
text_inputs=None
def language_loss(visual_prefix,text_inputs,labels):
    return .5*(language(visual_prefix)-labels).square().mean()
code,=re.findall(r'```python\n([^\x60]*)```',page)
exec(code)
assert connector.weight.grad.item()==autograd['frozen']['grad_w']==345
assert loss.item()==264.5 and language.weight.grad is vision.weight.grad is None

report=json.loads(files[vr+'report.json'])
assert digest(ROOT/vr/'report.json')==sources[vr+'report.json']
assert not report['decoder_loaded'] and report['answers_generated']==0
singles={(r['geometry'],r['image']):r for r in report['rows'] if 'image' in r}
records=[r for r in report['rows'] if 'diagnostic' in r]
assert len(singles)==24 and len(records)==4
with np.load(BytesIO(files[vr+'sampled-vectors.npz']),allow_pickle=False) as ar:
    assert len(ar.files)==72
    for (policy,image),r in singles.items():
        key=policy+'-'+image
        u=ar[key+'-vision']
        y=ar[key+'-projected']
        norms=ar[key+'-projected-norms']
        assert u.shape==(3,1024) and y.shape==(3,4096) and norms.shape==(576,)
        assert all(np.isfinite(t).all() for t in (u,y,norms))
        np.testing.assert_allclose(np.linalg.norm(y,axis=1),norms[r['selected_patch_ids']],rtol=1e-5,atol=1e-6)
    for row in get('real-model-inputs/dataset')['images']:
        image=row['image_id']
        u,v=(ar[k+'-'+image+'-projected'] for k in get('real-model-spec')['geometry_policies'])
        change=np.max(abs(u-v),axis=1)
        assert all((change==0)==(row['width']==row['height']))
        assert float(change.max())==prior['projector']['max_abs_sampled_change_by_image'][image]

layouts=[]
for r in records:
    key='results/real-inputs-v1/'+r['geometry']+'/'+r['diagnostic']+'-infer'
    message=get(key)
    assert message['image_ids']==r['image_order'] and message['labels'] is None
    assert message['input_length']==1177 and message['image_token_count']==1152
    with np.load(BytesIO(files[base+key+'-pixels.npz']),allow_pickle=False) as ar:
        pixels=ar['pixel_values']
        assert list(pixels.shape)==message['pixel_shape'] and sha(pixels.tobytes())==message['pixel_sha256']
        for i,image in enumerate(r['image_order']):
            assert sha(pixels[i].tobytes())==singles[r['geometry'],image]['pixels_sha256']
            assert np.argmin(r['slot_mean_abs_differences'][i])==i
    ids=message['input_ids']
    assert [i for i,v in enumerate(ids) if v==32000]==list(range(5,581))+list(range(583,1159))
    assert r['span_starts']==[5,583] and r['span_ends_exclusive']==[581,1159]
    layouts.append(ids)
assert len(layouts)==4 and all(v==layouts[0] for v in layouts)
script="""import {locate} from './docs/.vitepress/theme/utils/connector-slots.mjs'
import {readFileSync} from 'node:fs'
const {ids,records}=JSON.parse(readFileSync(0,'utf8'))
for(const r of records)ids.forEach((token,i)=>{
    const item=locate(r,i)
    if(item.token!==token)throw Error(String(i))
})"""
subprocess.run(['node','--input-type=module','-e',script],input=json.dumps(dict(ids=layouts[0],records=records)),
               text=True,check=True,cwd=ROOT)
extras=dict(cpu=digest(cpu),pin=PIN,archive=archive,sources=sources,counts=counts,modes=d['modes'],scores=records,
            input_ids=layouts[0],frozen=autograd['frozen'],released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
