from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/unified-multimodal.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from part16_public import public_files
from base64 import b64decode
from collections import Counter
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='3163a964e2ebd947a002d45189e0c7f6ebca8cef'
packages=['docs/public/labs/'+n+'/'+n+'.zip' for n in ['unified-results','multimodal-plan-inputs','checkpoint-selection']]
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

lab='labs/113-unified-multimodal/'
base='research/first-edition-review/part16-lab113/'
root=HERE/'part16-unified-replay-20261230.json'
sel=HERE/'part16-unified-selection-20261230.json'
cpu=read(root)
picked=read(sel)
for row,file in [(cpu,root),(picked,sel)]:
    assert row['released'] and row['pin']==pin and digest(file.with_suffix('.py'))==row['driver']
archives=[cpu['archive'],*picked['archives']]
for i,row in enumerate(archives):
    data=git(pin,packages[i])
    assert row['path']==packages[i] and sha(data)==row['sha256'] and len(data)==row['bytes']
    with get(i) as z:
        assert len(z.namelist())==row['entries'] and z.testzip() is None
assert len(cpu['replay'])==6 and cpu['tasks']==4032 and cpu['image_arrays']==1728
curve=picked['curve']
assert picked['selection']==curve['chosen_step']==1800 and picked['validation_records']==6720
assert [r['successes']['Q'] for r in curve['validation_rows']]==[86,152,152,154,152,152,275,330,346,332]
assert 'path/to/predictions' not in page and '第 1,800 步答对 346 道' in page
cmds=re.findall(r'^python .+$',page,flags=re.M)
assert cmds==["python -X utf8 labs/113-unified-multimodal/data_eval_v1.py build --output labs/113-unified-multimodal/results/my-data","python -X utf8 labs/113-unified-multimodal/data_eval_v1.py evaluate --data labs/113-unified-multimodal/results/my-data --predictions observed/val-0200/predictions.jsonl --split validation --output labs/113-unified-multimodal/results/my-evaluation","python -X utf8 labs/113-unified-multimodal/read_selection_curve.py","python -B -X utf8 labs/113-unified-multimodal/check_outputs.py","python -X utf8 labs/113-unified-multimodal/c_plan_eval_v1.py plan --output labs/113-unified-multimodal/results/my-c-plan"]
cases=read(ROOT/'docs/.vitepress/theme/data/unified-multimodal-examples.json')
for v in cases['sources']:
    assert digest(ROOT/v['path'])==v['sha256'] and (ROOT/v['path']).stat().st_size==v['bytes']
key='docs/public/labs/unified-results/index.json'
public=dict(public_files(pin,[key]))
assets={key:sha(public[key])}
panel=json.loads(public[key])
runs=panel['runs']
assert len(runs)==36
counts=Counter()
blind=0
with get(0) as z:
    def fetch(rel):return z.read('unified-results/'+rel)
    assert public[key]==fetch(key)
    scenes={r['scene_id']:r['pixel_sha256'] for r in map(json.loads,fetch(lab+'results/data-v1/scenes.jsonl').splitlines())}
    for value,tone in zip(panel['originals'],['dim','bright'],strict=True):
        assert sha(b64decode(value,validate=True))==scenes['f10-red-'+tone+'-top_left-solid']
    for name,run in runs.items():
        sharing,rep,seed,mode=name.split('|')
        job=sharing+'-'+rep+'-seed'+seed
        stem=base+'test/'+job+'/'+mode+'/'
        saved=fetch(stem+'predictions.jsonl')
        pred={v['request_id']:v for v in map(json.loads,saved.splitlines())}
        metrics=json.loads(fetch(stem+'metrics.json'))
        truth={v['request_id']:v for v in metrics['rows']}
        assert len(pred)==len(truth)==672 and set(pred)==set(truth)
        for k,n in run['scores'].items():assert metrics['tasks']['Q/'+k]['successes']==n
        assert run['answers']==[pred['f10-red-'+tone+'-top_left-solid/q-brightness']['answer'] for tone in ['dim','bright']]
        if rep=='brightness_blind' or mode=='no_image':
            for rid,v in pred.items():
                if '-dim-' in rid and rid.endswith('/q-brightness'):
                    assert v['answer']==pred[rid.replace('-dim-','-bright-')]['answer']
                    blind+=1
            assert run['scores']['brightness']<=48
        for item in run['outputs']:
            rid=item['request']
            raw=b64decode(item['rgb'],validate=True)
            image=pred[rid]['image']
            assert len(raw)==768 and raw==bytes(v for row in image for pixel in row for v in pixel)
            assert item['area']==sum(max(p)-min(p)>=40 for row in image for p in row)
            assert item['success']==truth[rid]['success']
        counts[mode]+=1
        if seed=='11' and sharing=='shared':
            hit,=[v for v in cpu['replay'] if v['name']==job and v['mode']==mode]
            assert hit['predictions']==sha(saved) and hit['step']==run['step']
assert counts==dict(full=12,no_image=12,no_text=12) and blind==24*48
scores=dict(runs={k:[v['step'],v['scores']['brightness'],v['answers'],[o['area'] for o in v['outputs']]] for k,v in runs.items()})
extras=dict(pin=pin,archives=archives,assets=assets,scores=scores,cpu=digest(root),selection=digest(sel),
            commands=len(cmds),blind_pairs=blind,images=108,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
