"""Recompute every output lane and run the second reader archive with all cut patterns."""
from fractions import Fraction as F
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import ast
import json
import math
import re
import struct
import sys
from part11_proof import ROOT,digest,save,sha,git,run
from part12_bundle import PIN,lab,record

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/kernel-tiles.md'
SMALL='docs/public/labs/numeric-steps/numeric-steps.zip'
NOTICE='docs/public/notices/Triton-MIT.txt'


def counts(vector):
    data=git(PIN,SMALL)
    assert sha(data)=='9e22847126a8ff9d30fc1e77144b4b80fb68956c93e69f4dfb08a7c64a483300'
    assert sha(data)+'  '+SMALL[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    cases={}
    with TemporaryDirectory(prefix='cpu-fusion-') as tmp,ZipFile(BytesIO(data)) as z:
        assert len(set(z.namelist()))==len(z.namelist())==7 and not z.testzip()
        top=Path(tmp).resolve()
        for name in ('fuse_chain.py','mechanisms.py'):
            path=lab(69)+name
            src=z.read('numeric-steps/'+path)
            assert src==git(PIN,path)==(ROOT/path).read_bytes()
            (top/path).parent.mkdir(exist_ok=True,parents=True)
            (top/path).write_bytes(src)
        for i in range(8):
            cuts=f'{i:03b}'
            for save_second in (False,True):
                opts=['--save-second'] if save_second else []
                out=run(top,lab(69)+'fuse_chain.py','--cuts',cuts,*opts)
                r=json.loads(out)
                second=[3*x+6 for x in vector]
                assert r['output']==[max(0,v)-5 for v in second]
                assert r['second']==(second if save_second else None)
                extra=13*int(save_second and cuts[1]=='0')
                total=26*(1+cuts.count('1'))+extra
                expected=[26,total-26-extra,extra,total,64*total//13]
                assert [r[k] for k in ('endpoints','intermediate','extra_write','total','example_mb')]==expected
                bounds=[0]+[j for j,v in enumerate(cuts,1) if v=='1']+[4]
                assert r['groups']==[dict(first=a+1,last=b,reads=13,writes=13) for a,b in zip(bounds,bounds[1:])]
                cases[cuts+'/'+str(int(save_second))]=expected
    assert not top.exists()
    return dict(path=SMALL,sha256=sha(data),bytes=len(data)),cases


def addresses(v,s,m):
    assert [g['group'] for g in (v,s,m)]==['V','S','M']
    for g,n in zip((v,s,m),(13,15,35)):
        assert g['writes_per_output']==[1]*n and sorted(x['address'] for x in g['stores'])==list(range(n))
    assert v['output']==[3*i-5 for i in range(13)]
    assert [(a['offset'],a['valid']) for p in v['programs'] for a in p['lanes']]==[(i,i<13) for i in range(16)]
    assert sorted(r['address'] for r in s['reads'])==[8*i+j for i in range(3) for j in range(5)]
    assert all(x['value']!=123456 for x in s['reads'])
    assert all(x['address']==x['row']*5+x['col'] for x in s['stores'])
    assert [[r['row'] for r in p['rows']] for p in s['programs']]==[[0,2],[1]]
    for p in s['programs']:
        for row in p['rows']:
            i=row['row']
            assert [x['potential_address'] for x in row['lanes']]==list(range(i*8,i*8+8))
            assert [x['reduction_value'] for x in row['lanes']]==s['inputs']['dense_rows'][i]+['-inf']*3
    assert s['output'][:5]==[.2]*5 and s['output'][5:10]==s['output'][10:]
    weights=[math.exp(i) for i in range(-4,1)]
    assert all(math.isclose(e/sum(weights),v,rel_tol=1e-14) for e,v in zip(weights,s['output'][5:10]))
    cases={}
    for p,prog in enumerate(m['programs']):
        row,col=[(0,0),(1,0),(0,1),(1,1),(2,0),(2,1)][p]
        assert prog['program']==p and (prog['tile_m'],prog['tile_n'])==(row,col)
        assert prog['actual_group_m']==(2 if p<4 else 1)
        assert sum(r['program']==p for r in m['reads'])==18
        items=[]
        for l,slot in enumerate(prog['output_lanes']):
            i,j=2*row+l//4,4*col+l%4
            valid=i<5 and j<7
            assert slot==dict(row=i,col=j,valid=valid)
            a,b=i%5,j%7
            terms=[]
            for k in range(4):
                t=prog['k_tiles'][k//2]
                left=t['A_lanes'][l//4*2+k%2]
                right=t['B_lanes'][k%2*4+l%4]
                assert left['raw_row']==i and right['raw_col']==j
                assert left['wrapped_row']==a and right['wrapped_col']==b
                assert left['valid_k']==right['valid_k']==(k<3)
                assert left['k']==right['k']==k
                if k==3:assert left['value']==right['value']==0
                terms.append(left['value']*right['value'])
            assert sum(terms)==14*(a+1)*(b-3)
            hits=[r for r in m['stores'] if (r['program'],r['row'],r['col'])==(p,i,j)]
            assert len(hits)==int(valid)
            if valid:
                assert hits[0]['value']==sum(terms) and hits[0]['address']==7*i+j
            items.append([i,j,a,b,terms,valid,sum(terms),sum(terms)+terms[0]])
        cases['p'+str(p)]=[row,col,items]
    return cases


def budgets():
    assert (29+7)//8==4 and [i for i in range(24,32) if i<29]==list(range(24,29))
    assert math.isclose(5*math.exp(-2)/(5*math.exp(-2)+3),5/(5+3*math.e**2))
    assert (2*10+3*2)*4==104
    assert 2*128*257*4==263168 and 12+3*2*(5+10)==102
    assert (1+5+25//.5+100//.5)*3+1==769
    def half(v):return struct.unpack('e',struct.pack('e',v))[0]
    assert half(1+2**-12)==1 and half(1+2**-12)*1!=1+2**-12
    counts=[]
    for m,n,k in ((5,7,3),(65,67,33)):
        nums=[sum(((i+2*t)%7-3)*((2*t+j)%9-4) for t in range(k)) for i in range(m) for j in range(n)]
        assert max(map(abs,nums))<=12*k<=396
        assert all(F(half(v/64))==F(v,64) for v in nums)
        counts.append([len(nums),min(nums),max(nums)])
    return counts


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,ref=record(69)
    code=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.S|re.M)
    assert len(code)==4
    for block in code:ast.parse(block)
    cases=addresses(*ref['groups'])
    stats=budgets()
    extra,scores=counts(ref['groups'][0]['output'])
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=cases,parsed=[sha(t.encode()) for t in code],
                   scores=scores,extra=extra,integerReferences=stats,notice=digest(ROOT/NOTICE)))
