"""Match 1601 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='26867d6a1964937da93d857d65e033ba01b49511'
STEM='research/first-edition-review/part16a-goals-20261230'
TESTS=["tests/sampling-columns.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/image-axis.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    name='research/first-edition-review/part16-vision-replay-20261230'
    receipt=files[name+'.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['released'] and cpu['driver']==sha(files[name+'.py']) and cpu['archive']==lab['archive']
    assert cpu['labs']['97']['identical']==189 and not cpu['pretrained_forward']
    assert all(sha(z.read('vision-alignment/'+k))==v for k,v in lab['sources'].items())
    assert lab['changed_yx']==[[y,3] for y in range(1,6)]
    assert [r['passed'] for r in lab['versions']]==[False,True]
    assert lab['counts']==dict(completed=31,rejected=13,stages=155,elements=1485)
    data=json.loads(files['docs/.vitepress/theme/data/image-input-examples.json'])
    assert lab['scores']['examples']==data['examples']
    examples={v['id']:v for v in data['examples']}
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1601
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(4) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='column':
            k,a,b,val=args
            row=lab['cases'][k]
            assert a==row['ratio']+' → 列 '+str(row['ideal'])
            location,idx=b.split(' → 列 ')
            assert float(location)==row['point'] and int(idx)==row['chosen'] and int(val)==row['original']+1
            key+=k
        elif key=='stage':
            sid,i,x,y,txt,tensor=args
            rec=examples[sid]
            current=rec['stages'][i]
            assert [x+1,y+1]==current['size']
            v=current['samples'][y][x]
            assert json.loads(txt)==(v if isinstance(v,list) else [v])
            if i==4:
                assert len(tensor)==3
                for value,channel in zip(tensor,rec['tensor']['values'],strict=True):
                    assert abs(value-channel[y][x])<=5.01e-7
            else:assert tensor is None
            key+=sid+str(i)
        else:
            assert key=='flip'
            k,j,source,items=args
            original=j+1 if k.startswith('raw/') else (j//4)*4+4-j%4
            assert source=='#'+str(original) and items==lab['scores']['axis'][k][j]
            key+=k+'-'+str(j)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==656


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1601],TESTS,check)
