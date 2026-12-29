"""Compare paired projections and all payload rows against the stored reader data."""
import json
import math
from pathlib import Path
from part10_audit import verify,sha

REV='f81c5dfb88107e7694d7024f27ae266e066f944e'


def check(lab,site,z,files):
    data=lab['cases']
    assert lab['released'] and len(lab['listings'])==6 and len(site['states'])==240
    assert data==json.loads(files['docs/.vitepress/theme/data/nf4-costs.json'])
    raw=z.read('finetuning-experiments/labs/53-low-rank-adaptation/outputs/cpu-formal/report.json')
    assert sha(raw)==data['report']
    archive=json.loads(raw)
    assert sum(row['coordinate_count'] for row in archive['gradient_cases'].values())==243
    assert sum(row['coordinate_count'] for row in archive['quantized_network'].values())==92
    assert archive['memory']['static_core_bytes']==4777392
    assert lab['missing']==[[],['A','B'],[]]
    assert [r['duplicated'] for r in lab['reload']]==[8,4,0]
    assert [r['restored'] for r in lab['reload']]==[8,6,4]
    for x in [lab['cancellation'],archive['quantization_real_blocks']['error']]:
        assert math.isclose(x['total_mse'],x['nf4_mse']+x['scale_mse']+x['cross_term'],abs_tol=1e-14)
        assert x['cross_term']<0
    assert lab['cancellation']['total_mse']<lab['cancellation']['nf4_mse']
    assert archive['quantization_real_blocks']['error']['total_mse']>archive['quantization_real_blocks']['error']['nf4_mse']
    assert [r['nf4'] for r in lab['updates']]==[False,True]
    for run in lab['updates']:
        full,cut=run['path']
        assert min(full)>0 and cut==[0.,0.,full[2]]
        first=run['steps'][0]
        assert [s['ratio'] for s in run['steps']]==[1,.5,2]
        for s in run['steps']:
            assert s['first']==first['first'] and min(s['nextA'])>0
            assert [v*s['ratio']**2 for v in first['delta']]==s['delta']
    opt=json.loads(files['docs/.vitepress/theme/data/optimizer-objects.json'])['trials']
    assert len(opt)==3 and len(data['records'])==17
    for width in (320,1280):
        for px in (17,22):
            s=[v[2:] for v in site['states'] if v[:2]==[width,px]]
            assert s[0]==[1004,'exercise',px==17] and s[25]==[1005,'exercise',px==17]
            for index,(lesson,key,mode,layer,proj,metrics,grad,change) in enumerate(s[1:25]):
                assert [lesson,key,mode,layer,proj]==[1004,'matrix',index//8,index//4%2,'qkvo'[index%4]]
                assert metrics==[[16,16,16],[0,8,0],[16,8,8]][mode]
                lookup={item['key']:item for item in opt[mode]['rows']}
                for field,numbers in [('gradient',grad),('change',change)]:
                    for label,shown in zip('AB',numbers,strict=True):
                        value=lookup[str(layer)+proj+label][field]
                        assert math.isclose(float(shown),value,rel_tol=.005) if value else shown=='0'
            expected=[]
            for split in (False,True):
                for row in data['records']:
                    n=row['n']
                    lengths=[math.ceil(n/2),n//2] if split else [n]
                    packed,g,h=[sum(math.ceil(k/b) for k in lengths) for b in (2,64,16384)]
                    plain=packed+g*4
                    dq=packed+g+h*4+4*len(lengths)
                    assert row['split' if split else 'single']==[packed,g,h,plain,dq]
                    label='双量化'+('节省' if plain>dq else '多用')+f' {abs(plain-dq)} 字节'
                    expected.append([1005,'storage',n,split,[packed,g*4,plain],[packed,g,4*h,4*len(lengths),dq],label])
            assert s[26:]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1004,1005],["tests/nf4-costs.test.mjs","tests/optimizer-objects.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/math-rendering.test.mjs"],check)
