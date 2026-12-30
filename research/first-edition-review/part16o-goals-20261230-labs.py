from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/flow-matching.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from tempfile import TemporaryDirectory
from part16_public import public_files
import subprocess,sys,math,shlex
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='c57e38a54ec391f03aee1208c8db7f614bc8a2f2'
packages=["docs/public/labs/flow-errors/flow-errors.zip","docs/public/labs/flow-points/flow-points.zip"]
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

lab='labs/111-flow-matching/'
base='research/first-edition-review/part16-lab111/oracle-v1/'
f=HERE/'part16-flow-replay-20261230.json'
cpu=read(f)
assert cpu['pin']==pin and cpu['driver']==digest(f.with_suffix('.py')) and cpu['released']
archives=cpu['packages']
for row,key in zip(archives,packages,strict=True):
    data=git(pin,key)
    assert key==row['path'] and sha(data)==row['sha256'] and len(data)==row['bytes']
cases=read(ROOT/'docs/.vitepress/theme/data/flow-examples.json')
for src in cases['sources']:
    raw=git(pin,src['path'])
    assert sha(raw)==src['sha256'] and len(raw)==src['bytes']
    if (ROOT/src['path']).exists():assert digest(ROOT/src['path'])==sha(raw)
routes=sorted({v['route'] for v in cpu['observed']})
names=['docs/public/labs/flow-points/'+route.replace('/','--')+'--'+part+'.json' for route in routes for part in ('dev','test')]
assets={}
pairs=0
views=[]
outputs=[]
blocks=re.findall('^'+chr(96)*3+r'powershell\n(.*?)\n'+chr(96)*3,page,re.S|re.M)
assert len(blocks)==9
with TemporaryDirectory(dir=ROOT/'tmp',prefix='flow151-') as tmp:
    work=Path(tmp).resolve()
    def put(k,data):
        p=work/k
        assert p.resolve().is_relative_to(work) and not p.exists()
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    for i in [0,1]:
        with get(i) as z:
            assert len(z.namelist())==archives[i]['entries']
            for k in z.namelist():
                rel=k.split('/',1)[1]
                if '/' in rel:put(rel,z.read(k))
    index=lab+'a-evidence-index-v1.json'
    for k in [index,lab+'a_read_evidence.py']:put(k,git(pin,k))
    groups=read(work/index)['groups']
    for row in groups:
        k=lab+row['report']
        raw=git(pin,k)
        assert sha(raw)==row['sha256'] and len(raw)==row['bytes']
        put(k,raw)
    for cmd in '\n'.join(blocks).splitlines():
        args=shlex.split(cmd)
        assert args[0]=='python' and any(k in args for k in [lab+v+'.py' for v in ['a_cancellation','a_playground','a_read_evidence','b_read_points']])
        assert all('..' not in s for s in args)
        if '--output' in args:assert args[-1]==lab+'results/my-flow-01.json'
        out=subprocess.check_output([sys.executable,'-B',*args[1:]],cwd=work,timeout=60)
        outputs.append(json.loads(out))
    assert len(outputs)==14
    cancel=outputs[4]
    assert cancel==read(work/'docs/.vitepress/theme/data/flow-cancellation.json')==read(ROOT/'docs/.vitepress/theme/data/flow-cancellation.json')
    for v in cancel['cases']:
        assert abs(v['field']+v['solver']-v['total'])<1e-13
    groups=outputs[5]['groups']
    assert len(groups)==12 and sum(v['cases'] for v in groups)==110 and sum(v['recorded_failed'] for v in groups)==1
    fail,=outputs[6]['saved_failed_cases']
    assert fail['saved_case']['passed']==False and outputs[7]['case_number']==1
    for v in outputs[8:13]:
        assert v['n']==4096 and v['new_field_calls']==0 and format(v['distance'],'.3f' if v['nfe']==16 else '.6f') in page
        if v['nfe']==16:assert f"{v['sliced_w2_squared']:.6f}" in page
    assert outputs[12]['slot']==outputs[12]['worst_slot']==2427
    assert outputs[13]==read(work/args[-1]) and outputs[13]['result']==outputs[2]['result']
    before=digest(work/args[-1])
    repeat=subprocess.run([sys.executable,'-B',*args[1:]],cwd=work,capture_output=True,timeout=30)
    assert repeat.returncode!=0 and digest(work/args[-1])==before and '已经存在' in repeat.stderr.decode('utf8')
    sys.path.insert(0,str(work/lab))
    import b_read_points as reader
    for key,raw in public_files(pin,names):
        assets[key]=sha(raw)
        doc=json.loads(raw)
        route,part,count=doc['route'],doc['split'],doc['count']
        slug=route.replace('/','--')
        assert key.endswith('/'+slug+'--'+part+'.json')
        fine=reader.points(work/base/('oracle-reference--'+slug),part+'-fine.npy',count)
        assert doc['baseline']==[list(p) for p in fine[:256]]
        assert len(doc['rows'])==10
        for v in doc['rows']:
            n,m=v['nfe'],v['method']
            old,=[a for a in cpu['observed'] if (a['route'],a['split'],a['nfe'],a['method'])==(route,part,n,m)]
            out=reader.points(work/base/f'oracle-sample-eval--{slug}--{m}-nfe{n}',part+'-points.npy',count)
            assert v['dots']==[list(p) for p in out[:256]]
            assert v['actual']==list(out[v['worst']]) and v['fine']==list(fine[v['worst']])
            assert v['worst']==old['worst_slot'] and v['steps']==old['steps']
            for x,y in [('mean','mean_distance'),('maximum','maximum'),('sliced','sliced')]:assert abs(v[x]-old[y])<1e-11
            pairs+=256
            views.append([route,part,n,m,v['worst']])
            if (route,part,n,m)==('M8/linear/full','test',16,'midpoint'):
                other=reader.points(work/base/f'oracle-sample-eval--{slug}--{m}-nfe{n}',part+'-independent.npy',count)
                swapped=[out[1],out[0],*out[2:]]
                assert reader.sliced(swapped,other)==reader.sliced(out,other)
                distance=lambda arr:[math.dist(a,b) for a,b in zip(arr[:2],fine[:2],strict=True)]
                swap=[distance(arr) for arr in [out,swapped]]
                assert min(swap[1])>max(swap[0])
                assert all(f'{value:.6f}' in page for row in swap for value in row)
assert not work.exists() and pairs==30720 and len(set(tuple(v[:4]) for v in views))==120
scores=dict(views=views,cancel=cancel['cases'])
extras=dict(pin=pin,archives=archives,assets=assets,scores=scores,cpu=digest(f),pairs=pairs,swap=swap,blocks=len(blocks),
            commands=len(outputs),refused_overwrite=True,history=[len(groups),sum(v['cases'] for v in groups),fail['case_number']],released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
