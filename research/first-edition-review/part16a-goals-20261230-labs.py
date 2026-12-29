from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/image-inputs.md'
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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/labs/97-image-inputs/')}
sources={k:sha(b) for k,b in files.items()}

from PIL import Image
import numpy as np
from collections import Counter
receipt=HERE/'part16-vision-replay-20261230.json'
cpu=read(receipt)
assert cpu['archive']==archive and cpu['driver']==digest(receipt.with_suffix('.py')) and cpu['released']
base='labs/97-image-inputs/'
r=base+'results/reference-v1/'
def get(k):return json.loads(files[base+k+'.json'])
def trace(k):return json.loads(files[r+'cases/'+k+'/trace.json'])
data=read(ROOT/'docs/.vitepress/theme/data/image-input-examples.json')
assert cpu['labs']['97']['reference']==data['report']['sha256']==sources[r+'report.json']
assert len(data['examples'])==14
count=Counter()
for item in data['examples']:
    key=item['id']
    src=item['source']
    assert src['sha256']==sources[src['path']] and src['bytes']==len(files[src['path']])
    rec=trace(key)
    assert all(item[k]==rec[k] for k in ('stages','tensor','rgb_size','valid_output_box','output_edge_to_input_edge'))
images=get('source-files')['files']
assert len(images)==24
for item in images:
    f=item['file']
    assert sources[base+f['path']]==f['sha256'] and len(files[base+f['path']])==f['bytes']
for spec in get('cases'):
    key=spec['case_id']
    row=trace(key)
    prefix=r+'cases/'+key+'/'
    assert json.loads(files[prefix+'evaluation.json'])['passed']
    if row['status']=='rejected':
        assert row['error_code'] and row['tensor'] is None and prefix+'tensor.f32le' not in files
        count['rejected']+=1
        continue
    assert row['status']=='completed'
    count['completed']+=1
    assert [s['stage'] for s in row['stages']]==['decoded','oriented','rgb','cropped','geometry']
    for stage in row['stages']:
        array=np.array(stage['samples'],dtype=np.uint8)
        assert list(array.shape)==stage['shape'] and list(array.shape[1::-1])==stage['size']
        assert sha(array.tobytes())==stage['sample_bytes_sha256']
        count['stages']+=1
    with Image.open(BytesIO(files[prefix+'final-rgb.png'])) as im:
        assert im.mode=='RGB' and im.tobytes()==array.tobytes()
    t=spec['tensor']
    if t['channel_order']=='BGR':array=array[:,:,::-1]
    values=array.astype(np.float32)/np.float32(255)
    norm=(values-np.array(t['mean'],np.float32))/np.array(t['std'],np.float32)
    tensor=np.ascontiguousarray(norm.transpose(2,0,1),dtype='<f4')
    saved=row['tensor']
    assert tensor.shape==tuple(saved['shape']) and saved['c_contiguous']
    assert tensor.tobytes()==files[prefix+'tensor.f32le'] and tensor.tolist()==saved['values'],key
    assert saved['sha256']==sha(tensor.tobytes())
    for shape,step,real in zip(tensor.shape,tensor.strides,saved['strides'],strict=True):
        if shape>1:assert step==real
    count['elements']+=int(tensor.size)
assert count['completed']==31 and count['rejected']==13
grid=np.array(trace('I01')['stages'][0]['samples'])
assert np.array_equal(np.rot90(grid,k=-1),np.array(trace('O06')['stages'][1]['samples']))
crop=next(v['crop'] for v in get('cases') if v['case_id']=='G02')
left,top,right,bottom=crop
assert np.rot90(grid,k=-1)[top:bottom,left:right].tolist()==trace('G02')['stages'][3]['samples']
assert trace('C02')['stages'][0]['samples']==trace('C03')['stages'][0]['samples']
assert trace('C02')['stages'][2]['samples']!=trace('C03')['stages'][2]['samples']
assert trace('A01')['tensor']['shape']==[3,1,4]
assert trace('A01')['tensor']['strides']==[16,48,4]
for cid,bg in [('A01',255),('A02',0)]:
    a=np.array(trace(cid)['stages'][0]['samples'],int)
    alpha=a[:,:,3:]
    assert ((a[:,:,:3]*alpha+(255-alpha)*bg+127)//255).tolist()==trace(cid)['stages'][2]['samples']
cases={}
for cid,w in [('G08',8),('G09',7),('G12',2)]:
    ratio=4/w
    current=ratio/2
    item=trace(cid)
    y=item['valid_output_box'][1]
    for x in range(w):
        ideal=F(2*(2*x+1),w)
        index=int(current)
        original=index if cid!='G12' else 3-index
        assert grid[0,original].tolist()==item['stages'][4]['samples'][y][x]
        cases[f'{cid}/{x}']=dict(ideal=int(ideal),ratio=f'{2*(2*x+1)}/{w}',point=current,chosen=index,original=original)
        current+=ratio
assert [k for k,x in cases.items() if x['ideal']!=x['chosen']]==['G09/3']
prior=next(x for x in get('expectations')['cases'] if x['case_id']=='G09')
after,=get('expectations-amendment-v2')['replacements']
delta=np.any(np.array(prior['rgb_pixels'])!=np.array(after['rgb_pixels']),axis=-1)
diff=np.argwhere(delta).tolist()
assert diff==[[y,3] for y in range(1,6)]
assert after['rgb_pixels']==trace('G09')['stages'][4]['samples']
scripts=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.M|re.S)
assert len(scripts)==3
with TemporaryDirectory(dir=ROOT,prefix='columns-') as tmp:
    work=Path(tmp).resolve(strict=True)
    for k,b in files.items():
        if k.startswith(r):continue
        out=work/k
        assert out.resolve().is_relative_to(work)
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(b)
    def command(*args,code=0):
        p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=work,encoding='utf8',capture_output=True,timeout=90)
        assert p.returncode==code,(p.stdout+p.stderr)[-420:]
        return p.stdout.splitlines()
    results=[]
    for rev in ['v1','v2']:
        folder=base+'results/columns-'+rev
        command(base+'run.py','--case','G09','--output',folder,'--expectation-revision',rev,code=int(rev=='v1'))
        run=read(work/folder/'report.json')
        assert not run['full_matrix'] and run['case_count']==1 and run['cases_passed']==int(rev=='v2')
        for leaf in ('final-rgb.png','tensor.f32le'):
            path='cases/G09/'+leaf
            assert digest(work/folder/path)==sources[r+path]
        results.append(run['cases'][0])
    assert command('-c',scripts[0])==['PNG RGB (4, 3)','(10, 5, 245)']
    assert command('-c',scripts[2])==['[40, 20, 215]','[245, 5, 10]']
    env={}
    with Image.open(work/base/'fixtures/grid.png') as im:
        env['rgb_image']=im
        exec(scripts[1],env)
        assert env['chw'].tobytes()==files[r+'cases/I01/tensor.f32le']
assert not work.exists()
axis={}
for alpha in (0,1):
    arr=np.dstack((grid,np.full((3,4),255))) if alpha else grid
    for mode in ('one','raw','batch'):
        flipped=arr[:,:,::-1] if mode=='raw' else arr[:,::-1,:]
        axis[f'{mode}/{alpha}']=flipped.reshape(12,-1).tolist()
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(receipt),counts=dict(count),changed_yx=diff,versions=results,
            scores=dict(axis=axis,examples=data['examples']))
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
