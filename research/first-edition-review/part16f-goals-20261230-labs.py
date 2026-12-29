from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='d93343bc6b77aa5ecc18ffd101110cdbdca02547'
NAME='instruction-evidence'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==19872875 and len(names)==len(set(names))==983 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==36692122
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/102-multimodal-instruction/',NAME+'/research/first-edition-review/part16-instruction-record/windows/',NAME+'/research/first-edition-review/part16-instruction-record/lesson-observations.json'))}
sources={k:sha(b) for k,b in files.items()}

import math
import numpy as np
from PIL import Image
import unicodedata
base='labs/102-multimodal-instruction/'
vr='research/first-edition-review/part16-instruction-record/'
tiny=base+'results/tiny-model-v1/'
frozen=base+'results/model-inputs-v3/'
cpu=HERE/'part16-instruction-replay-20261230.json'
prior=read(cpu)
assert prior['archive']==archive and prior['released'] and digest(cpu.with_suffix('.py'))==prior['driver']
def get(k):return json.loads(files[k+'.json'])
def npz(k):return np.load(BytesIO(files[k+'.npz']),allow_pickle=False)
d=read(ROOT/'docs/.vitepress/theme/data/instruction-examples.json')
assert len(d['sources'])==57
for row in d['sources']:
    path=row['path']
    assert sources[path]==row['sha256'] and len(files[path])==row['bytes']
assets={}
for k,row in d['images'].items():
    path='docs/public'+row['url']
    assert row['sha256']==digest(ROOT/path)==sources[base+'inputs-v1/assets/'+k+'.png']
    with Image.open(ROOT/path) as im:
        assert im.mode==row['mode'] and im.size==(row['width'],row['height']) and sha(im.tobytes())==row['pixel_sha256']
    assets[path]=digest(ROOT/path)
targets={r['id']:r for r in get(base+'results/evaluation-v1/targets')['targets']}
records={r['id']:r for r in map(json.loads,files[base+'inputs-v1/records.jsonl'].splitlines())}
for item in d['evidence']:
    r=records[item['id']]
    assert r['messages'][-1]['content']==item['answer']==targets[item['id']]['expected_answer']
    assert item['evidence']==targets[item['id']]['final_evidence']
    assert item['question'] in [v['text'] for v in r['messages'][-2]['content'] if v['type']=='text']
assert len(targets)==39
scoring=get(base+'results/evaluation-v1/scoring-case-results')['cases']
assert len(scoring)==len(d['scoring'])==32
for item in scoring:
    row=d['scoring'][item['id']]
    assert item['passed'] and all(row[k]==item[k] for k in ('id','expected','score'))
    target=targets[row['target']['id']]
    assert target['expected_answer']==row['target']['answer'] and target['expected_fields']==row['target']['fields']
assert d['aggregate']==get(base+'results/evaluation-v1/aggregate-scores')['summary']
assert d['aggregate']['overall_success_fraction']==[36,39]
print('scoring checked')
for sid,item in d['labels'].items():
    prefix=frozen+'solo/'+sid+'/'
    trace=get(prefix+'trace')
    assert trace['assistant_spans']==item['spans'] and trace['images']==item['images']
    with npz(prefix+'arrays') as a:
        ids=item['input_ids']
        assert [ids]==a['input_ids'].tolist() and len(ids)==item['length']
        for policy,spans in [('last_assistant',item['spans'][-1:]),('all_assistant',item['spans'])]:
            labels=[-100]*len(ids)
            for span in spans:
                i,j=span['start'],span['end_exclusive']
                assert ids[j-1]==151645 and ids[j]==198
                labels[i:j]=ids[i:j]
            assert labels==item['labels'][policy]==a['labels_'+policy][0].tolist()
            assert sum(t!=-100 for t in labels)==item['targets'][policy]

for side,batch in d['batch'].items():
    with npz(tiny+'sft-input-'+side) as a:
        assert list(a['input_ids'].shape)==batch['shape']
        assert int((a['labels']!=-100).sum())==batch['targets']==41
        for row in batch['rows']:
            i=row['row']
            lo,hi=row['valid_interval']
            assert np.flatnonzero(a['attention_mask'][i]).tolist()==list(range(lo,hi))
            assert np.flatnonzero(a['labels'][i]!=-100).tolist()==row['target_positions']
            assert hi-lo==row['input_tokens'] and len(row['target_positions'])==row['targets']
            trace=get(frozen+'solo/'+row['id']+'/trace')
            assert row['images']==trace['image_order']
            with npz(frozen+'solo/'+row['id']+'/arrays') as b:
                l,r=row['patch_interval']
                if r>l:np.testing.assert_array_equal(a['pixel_values'][l:r],b['pixel_values'])
print('batches checked')
for sid,item in d['preferences'].items():
    for branch,record in item['branches'].items():
        prefix=frozen+('preferences/' if sid.startswith('P') else 'span-cases/')+sid+'/'+branch+'/'
        trace=get(prefix+'trace')
        assert record['mode']==trace['feedback_mode']
        assert unicodedata.normalize('NFC',record['raw_answer'])==record['nfc_answer']
        assert record['changed_codepoints']==trace['preference_mapping']['changed_codepoints']
        assert record['origins']==trace['assistant_spans'][-1]['normalization_origins']
        with npz(prefix+'arrays') as a:
            tokens=record['tokens']
            positions=np.flatnonzero(a['labels_last_assistant'][0]!=-100)
            assert [t['position'] for t in tokens]==positions.tolist()
            assert record['target_count']==len(positions)
            assert record['weight_sum']==sum(t['weight'] for t in tokens)
            for t in tokens:
                j=t['position']
                assert t['id']==int(a['input_ids'][0,j])
                assert t['weight']==float(a['preference_weights'][0,j])
print('preferences checked')

import torch
torch.set_num_threads(1)
snippet,=re.findall(r'```python\n([^\x60]*)```',page)
methods=['sequence_sum','target_mean','weighted_mean']
pairs={}
for i in range(1,5):
    sid=f'P{i:02d}'
    pairs[sid]={}
    for side in ['chosen','rejected']:
        with npz(tiny+'reference-'+sid+'-'+side) as ar:
            labels=torch.from_numpy(ar['labels'])
            logits=torch.from_numpy(ar['logits'])
            exec(snippet)
            assert abs(float(loss_sum)+float(ar['logps'].sum()))<1e-4
            arr=ar['logits'][0,:-1].astype(float)
            lab=ar['labels'][0,1:]
            mask=lab!=-100
            values=np.zeros_like(lab,dtype=float)
            values[mask]=arr[mask,lab[mask]]-np.logaddexp.reduce(arr[mask],axis=1)
            np.testing.assert_allclose(values,ar['logps'][0],atol=1e-6,rtol=1e-6)
            weights=ar['weights'][0,1:]
            assert int(count)==mask.sum()
            pairs[sid][side]=dict(sequence_sum=float(values.sum()),target_mean=float(values[mask].mean()),
                                  weighted_mean=float(values@weights/weights.sum()))
checks=get(tiny+'report')['checks']
for method in methods:
    item,=[row['details'] for row in checks if row['id'].endswith('_initial_'+method)]
    assert abs(item['mean_loss']-math.log(2))<1e-6 and len(item['pairs'])==4
    for pair in item['pairs']:
        assert pair['margin']==0 and pair['reference']==pair['policy']
        for side in ('chosen','rejected'):
            assert abs(pairs[pair['id']][side][method]-pair['reference'][side])<1e-5
    with npz(tiny+'preference-'+method) as ar:
        assert ar['gradient'].shape==(1600,) and np.any(ar['before']!=ar['after'])
        np.testing.assert_allclose(ar['gradient'],ar['sequential_average_gradient'],atol=1e-7,rtol=1e-5)

training=get(vr+'windows/training')
observed=get(vr+'lesson-observations')['training']
assert digest(ROOT/vr/'lesson-observations.json')==sources[vr+'lesson-observations.json']
assert sources[vr+'windows/training.json']==prior['history']
assert len(training['before'])==39
summary={}
for policy,arm in training['arms'].items():
    assert prior['windows'][policy]['final']==arm['final']
    assert arm['windows']==observed[policy]['windows'] and len(arm['windows'])==20
    totals=[]
    for i,w in enumerate(arm['windows'],1):
        assert i==w['update'] and len(w['microbatches'])==8
        n=0
        for row in w['microbatches']:
            sid=row['id']
            assert training['before'][sid]['split']=='train'
            assert get(frozen+'solo/'+sid+'/trace')['targets'][policy]==row['tokens']
            n+=row['tokens']
        assert n==w['targets']
        assert abs(w['mean_nll']-sum(q['nll'] for q in w['microbatches'])/n)<1e-10
        totals.append(n)
    summary[policy]=sum(totals)
    for split,result in observed[policy]['splits'].items():
        ids=[sid for sid,v in training['before'].items() if v['split']==split]
        assert len(ids)==result['records']
        for key,data in [('before',training['before']),('after',arm['after'])]:
            n=sum(data[i]['tokens'] for i in ids)
            assert n==result['tokens'] and abs(sum(data[i]['nll'] for i in ids)/n-result[key])<1e-10
for w,v in zip(observed['last_assistant']['windows'],observed['all_assistant']['windows'],strict=True):
    assert [r['id'] for r in w['microbatches']]==[r['id'] for r in v['microbatches']]
assert summary==dict(last_assistant=1593,all_assistant=1873)
cases={k:d[k] for k in ('graph','mixture','labels','batch','preferences','scoring','aggregate','evidence','images')}
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(cpu),summary=summary,assets=assets,pairs=pairs,
            scores=observed,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
