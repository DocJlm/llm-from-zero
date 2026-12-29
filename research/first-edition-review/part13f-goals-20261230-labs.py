"""Check both 1306 listings, Lab77 reports, the four small-scale cases and observer parameters."""
from fractions import Fraction as F
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import math
import re
import subprocess
import sys

from part11_proof import HERE,ROOT,digest,git,read,run,save,sha
reader=import_module('part13-reader-replay-20261230')
PAGE='docs/zh-cn/course/13-inference-deployment/affine-quantization.md'
SELF=Path(__file__).resolve()
BASE='labs/77-affine-quantization/'
EXTRA='docs/public/labs/numeric-steps/numeric-steps.zip'
SCALES=ROOT/BASE/'scale-cases.json'


def observers():
    import torch
    from torch.ao.quantization.observer import MinMaxObserver,PerChannelMinMaxObserver
    assert torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    rows=[]
    for values in ([-1,-.7,0,.4,2.75],[0,0],[2,2],[2,3,4]):
        obs=MinMaxObserver(dtype=torch.quint8,qscheme=torch.per_tensor_affine,quant_min=0,quant_max=15)
        obs(torch.tensor(values,dtype=torch.float32))
        s,z=obs.calculate_qparams()
        rows.append([s.item(),z.item()])
    assert rows[:2]==[[.25,4],[2**-23,0]]
    assert all(z==0 and math.isclose(s,x/15,rel_tol=1e-7) for (s,z),x in zip(rows[2:],[2,4]))
    obs=PerChannelMinMaxObserver(dtype=torch.qint8,qscheme=torch.per_channel_symmetric,ch_axis=0)
    obs(torch.tensor([[.25,.5,-.75,1],[2,-4,6,-8]]))
    scales,zeros=obs.calculate_qparams()
    assert zeros.tolist()==[0,0]
    assert all(math.isclose(s,x/127.5,rel_tol=1e-7) for s,x in zip(scales.tolist(),[1,8]))
    return dict(torch=str(torch.__version__),minmax=rows,channel=scales.tolist())


def arithmetic(data,fixture,scope):
    encode,decode=scope['encode'],scope['decode']
    def array(seq):return [F(x['exact']) for x in seq]
    def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
    scalar=data['scalar_affine']
    assert [F(r['original']['exact']) for r in scalar['rows']]==[F(-1),F(-7,10),0,F(2,5),F(11,4),F(17,5)]
    step=F(1,4)
    for line in scalar['rows']:
        x=F(line['original']['exact'])
        q=encode(x,step,4,0,15)
        assert line['code']==q and F(line['scaled']['exact'])==x/step
        assert line['rounded_before_zero_point']==round(x/step) and line['unclipped_code']==round(x/step)+4
        assert F(line['restored']['exact'])==decode(q,step,4)
        assert F(line['error']['exact'])==step*(q-4)-x
    assert [encode(x,step,4,0,15) for x in (F(-3,5),F(3,8),3,F(14,5))]==[2,6,15,15]
    assert encode(F(1,2),F(1),3,0,15)==3 and round(F(1,2)+3)==4
    assert scalar['packed_hex']=='0146f4' and scalar['true_count']==5
    assert [y for b in bytes.fromhex(scalar['packed_hex']) for y in divmod(b,16)]==[0,1,4,6,15,4]
    w=[[F(y) for y in row] for row in fixture['weights']]
    assert w==[array(row) for row in data['weights']]
    xs=[[F(v) for v in x['values']] for x in fixture['inputs']]+[[2,2,-2,5]]
    samples={}
    for row in (0,1):
        for i,x in enumerate(xs):
            orig=dot(w[row],x)
            if i<2:assert orig==array(data['baseline'][i]['output'])[row]
            paths=[]
            for j,model in enumerate(data['paths']):
                largest=max(abs(v) for group in ([w[row]] if j else w) for v in group)
                scale=largest/7
                assert scale==array(model['scales'])[row if j else 0]
                codes=[encode(v,scale,0,-7,7) for v in w[row]]
                assert codes==model['codes'][row]
                restored=[decode(q,scale,0) for q in codes]
                assert restored==array(model['restored_weights'][row])
                e=[a-b for a,b in zip(restored,w[row])]
                assert e==array(model['weight_errors'][row])
                terms=[a*b*28 for a,b in zip(e,x)]
                assert all(int(v)==v for v in terms)
                err=dot(e,x)
                assert dot(restored,x)==orig+err
                if i<2:
                    rec=model['samples'][i]
                    assert x==array(rec['input']) and orig+err==array(rec['output'])[row]
                    assert err==array(rec['output_error'])[row]
                    assert dot(array(rec['output_error']),array(rec['output_error']))==F(rec['output_squared_error_sum']['exact'])
                paths.append(dict(codes=codes,step=str(scale),terms=list(map(int,terms)),error=str(err),output=str(orig+err)))
            samples[f'{i}-{row}']=dict(input=list(map(int,x)),original=str(orig),paths=paths)
    for m,expected in zip(data['paths'],['383/3136','195/3136']):
        assert sum(x*x for row in m['weight_errors'] for x in array(row))/8==F(expected)==F(m['weight_mse']['exact'])
    script="""import {compareOutputs} from './docs/.vitepress/theme/utils/quantized-output.mjs'
    console.log(JSON.stringify(Object.fromEntries(process.argv.slice(1).map(k=>[k,compareOutputs(...k.split('-').map(Number))]))))"""
    actual=json.loads(subprocess.check_output(['node','--input-type=module','-e',script,*samples],cwd=ROOT))
    assert samples==actual
    return samples


def sums(weights):
    assert weights==[0,1,4,6,15]
    results={}
    for i,(w,x) in enumerate([(weights,[15,15,4,15,15]),(weights,weights),([15]*5,[15]*5)]):
        for bits in range(8,12):
            limit=1<<(bits-1)
            for reverse in (0,1):
                cells=[]
                total=sat=0
                for j in (reversed(range(5)) if reverse else range(5)):
                    prod=(w[j]-4)*(x[j]-4)
                    total+=prod
                    sat=min(limit-1,max(-limit,sat+prod))
                    cells.append([j+1,prod,total,(total+limit)%(limit*2)-limit,sat])
                results[f'{i}-{bits}-{reverse}']=cells
    return results


def secondary(top,files):
    raw=git(reader.PIN,EXTRA)
    assert sha(raw)+'  '+EXTRA[12:] in git(reader.PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    with ZipFile(BytesIO(raw)) as z:
        assert not z.testzip() and 'numeric-steps/'+BASE+'fixture.json' not in z.namelist()
        for leaf in ['affine_quantization.py','scale_limit.py']:
            file=BASE+leaf
            data=z.read('numeric-steps/'+file)
            if leaf.startswith('affine'):assert data==files[file]
            (top/file).parent.mkdir(parents=True,exist_ok=True)
            (top/file).write_bytes(data)
    outputs=[json.loads(run(top,'-S',BASE+'scale_limit.py','--power',str(k))) for k in range(8,12)]
    assert outputs==read(SCALES)
    assert [x['binary16']['multiplier'] for x in outputs]==[32512,65024,'inf','inf']
    return dict(path=EXTRA,bytes=len(raw),sha256=sha(raw)),outputs


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    archive,files=reader.bundle(reader.BOOK)
    a,b=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    scope={}
    exec(compile(b,PAGE,'exec'),scope)
    with TemporaryDirectory(prefix='affine-reader-') as d:
        top=Path(d)
        sources={}
        for path,value in files.items():
            if path.startswith(BASE):
                (top/path).parent.mkdir(exist_ok=True,parents=True)
                (top/path).write_bytes(value)
                sources[path]=sha(value)
        ref=read(top/BASE/'outputs/rational-report.json')
        replay=read(Path(reader.__file__).with_suffix('.json'))['ratios']['77']
        assert reader.key({k:v for k,v in ref.items() if k not in replay['excluded']})==replay['matched']
        run(top,'-S',BASE+'affine_quantization.py','--output','my-runs/affine-report.json')
        fresh=read(top/'my-runs/affine-report.json')
        assert reader.compare(fresh,ref,replay['excluded'])['matched']==replay['matched']
        cases=arithmetic(ref,read(top/BASE/'fixture.json'),scope)
        totals=sums(ref['scalar_affine']['unpacked_valid_codes'])
        (top/'sum_codes.py').write_text(a,'utf8')
        lines=run(top,'-S','sum_codes.py').splitlines()
        assert [list(map(int,line.split())) for line in lines[1:]]==[row[1:] for row in totals['0-8-1']]
        assert all(digest(top/k)==v for k,v in sources.items())
        extra,scales=secondary(top/'other',files)
    assert not top.exists()
    storage=[rows*((width+1)//2+math.ceil(width/group)*meta) for rows,width,group,meta in [(2,5,4,5),(3,7,4,3),(4096,4096,128,3)]]
    assert storage==[26,30,8781824]
    save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},sources=sources,archive=archive,pin=reader.PIN,extra=extra,cases=cases,
        scores=dict(sums=totals,scales=scales),storage=storage,observers=observers(),listings=[sha(s.encode()) for s in [a,b]]))
