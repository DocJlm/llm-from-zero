"""Check owners, named coordinates and storage lifetimes without replaying the checkpoint."""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext
from part11_proof import ROOT,digest,save,sha
from part12_parallel import record
import ast
import re
import math

PAGE='docs/zh-cn/course/12-training-systems/sharded-training-state.md'
SELF=Path(__file__).resolve()


def payload(r):
    events=r['payload']['events']
    snapshots=r['payload']['snapshots']
    assert len(events)==34 and len(snapshots)==12
    families=[['sharded_parameters'],['optimizer_m'],['optimizer_v'],
              ['child_ag_forward','child_ag_backward','root_ag_forward'],
              ['child_gradient'],['child_rs_input','root_rs_input'],['root_gradient']]
    active={}
    ever=set()
    index=0
    cases={'0':[],'1':[]}
    for snap in snapshots:
        while index<snap['after_events']:
            evt=events[index]
            index+=1
            sid=evt['storage_id']
            row={k:v for k,v in evt.items() if k!='action'}
            if evt['action']=='allocate':
                assert sid not in ever
                ever.add(sid)
                active[sid]=row
            else:
                assert evt['action']=='release' and active.pop(sid)==row
        assert len(snap['live'])==len(active)
        assert {x['storage_id']:x for x in snap['live']}==active
        for rank in (0,1):
            current=[x for x in active.values() if x['rank']==rank]
            sizes=[sum(x['slots'] for x in current if x['label'] in group) for group in families]
            assert sum(sizes)==sum(x['slots'] for x in current)
            assert sum(sizes)*8==snap['bytes_per_rank'][rank]
            cases[str(rank)].append(sizes)
    assert index==len(events) and len(active)==6
    for a,b in zip(*cases.values()):
        assert a[:3]==[8,8,8] and b[:3]==[8,5,5] and a[3:]==b[3:]
    assert [max(map(sum,rows))*8 for rows in cases.values()]==[352,304]
    assert cases['0'][2][3:]==[16,0,0,0] and cases['0'][9][3:]==[0,2,12,6]
    return cases


def update(r):
    stored=r['checkpoint']
    assert stored['restored_alias_is']==[True,True] and stored['roundtrip_equal']
    data=stored['saved_state']
    assert data==stored['loaded_state']==stored['reexported_state'] and data['step']==3
    expected={'E':[[0,1,2,3],[4,5]],'W':[[6,7],[8,9]],'b':[[10,11],[12]]}
    operations=r['operations']
    for op in operations:
        assert op['complete']
        ids=[x['coordinate'] for x in op['layout']]
        assert ids==([0,1,2,3,10,11,4,5,None,None,12,None] if op['group']=='root' else [6,7,8,9])
    # Independently read the four E contributions in common units of 1/32.
    rows=[[2,4,6,8,10,12],[-2,-3,-4,-5,-6,-7],[-1,-2,-3,-4,-5,-6],[6,8,10,12,14,16]]
    numerators=[sum(values) for values in zip(*rows)]
    numerators.extend([0,-3,2,-5,-1,3,-4])
    owner={}
    for rank,node in enumerate(data['ranks']):
        for tag,part in node['parameters'].items():
            assert part['indices']==expected[tag][rank]
            assert all(len(part[k])==len(part['indices']) for k in 'pmv')
            for local,j in enumerate(part['indices']):
                assert j not in owner
                owner[j]=[rank,tag,local]
                g=F(numerators[j],64)
                p=F(j-6,8)
                m=(F(j%3-1,16)+g)/2
                v=F(3,4)*F(j%4+1,32)+g*g/4
                with localcontext() as ctx:
                    ctx.prec=60
                    dec=lambda x:Decimal(x.numerator)/Decimal(x.denominator)
                    y=dec(p)-dec(m/F(7,8))/16/(dec(v/F(37,64)).sqrt()+Decimal(1)/1024)
                for k,value in [('p',y),('m',m),('v',v),('g',g)]:
                    ref=float(value)
                    compare,=[x for x in r['comparisons'] if x['field']==k and x['coordinate']==j]
                    for x in [compare['reference'],compare['candidate']]+([] if k=='g' else [part[k][local]]):
                        assert math.isfinite(x) and abs(x-ref)<=1e-12+abs(ref)*1e-12,(j,k,x,ref)
    assert sorted(owner)==list(range(13))
    assert len(r['candidate']['update_rows'])==13
    assert all(owner[x['coordinate']]==[x['rank'],x['parameter'],x['local_slot']] for x in r['candidate']['update_rows'])
    return dict(owners=[owner[i] for i in range(13)],gradientTimes64=numerators)


def exercises():
    zero=lambda n,p:[16*n,4*n+F(12*n,p),2*n+F(14*n,p),F(16*n,p)]
    assert zero(1,4)==[16,7,5.5,4] and zero(8,8)==[128,44,30,16]
    full=16*10**12//1024
    assert full==15625000000 and 16*10**9<full+2**30<16*2**30<full+2*2**30
    assert F(4+4,4+2)==F(4,3)
    assert (F(1,4)-F(1,8)-F(1,2)+F(3,8))/2==0
    blocks=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.S|re.M)
    assert len(blocks)==5
    parsed=[ast.parse(s) for s in blocks]
    assert isinstance(parsed[-2].body[0],ast.If) and isinstance(parsed[-1].body[0],ast.Assign)
    assert isinstance(parsed[-1].body[1],ast.If)
    return [sha(x.encode()) for x in blocks]


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,r=record(73)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=payload(r),coordinates=update(r),parsed=exercises()))
