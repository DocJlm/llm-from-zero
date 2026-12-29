"""Recount references from tables, then read K/V through all 24 block permutations."""
from itertools import permutations
from fractions import Fraction
from pathlib import Path
import json
import math
import subprocess
from part11_proof import ROOT,digest,save
from part13_attention import attention

PAGE='docs/zh-cn/course/13-inference-deployment/cache-allocation.md'
SELF=Path(__file__).resolve()


def ownership():
    script="""import {blockHistory} from './docs/.vitepress/theme/utils/block-ownership.mjs'
    console.log(JSON.stringify(blockHistory()))"""
    rows=json.loads(subprocess.check_output(['node','--input-type=module','-e',script],cwd=ROOT))
    assert len(rows)==8
    logical={'A':['p0','p1','p2','x'],'B':['p0','p1','p2','y'],'C':['c0','c1']}
    forms=[
        {'A':([2,0],3,None)},
        {'A':([2,0],3,'x'),'B':([2,0],3,'y')},
        {'A':([2,1],4,'z'),'B':([2,0],3,'y')},
        {'A':([2,1],4,'z'),'B':([2,0],4,None)},
        {'A':([2,1],4,'z'),'B':([2,0],4,None),'C':([3],2,None)},
        {'A':([2,1],4,'z'),'B':([2,0],4,None),'C':([3],2,None)},
        {'B':([2,0],4,None),'C':([3],2,None)},{}]
    cases={}
    for i,(observed,plan) in enumerate(zip(rows,forms,strict=True),1):
        requests=[]
        blocks=[dict(slots=[None,None],refs=0,reads=[]) for _ in range(4)]
        for name,(table,n,pending) in plan.items():
            requests.append(dict(name=name,table=table,n=n,pending=pending))
            assert len(set(table))==len(table)==math.ceil(n/2)
            for j in range(n):
                a,r=divmod(j,2)
                old=blocks[table[a]]['slots'][r]
                token=logical[name][j]
                assert old in (None,token)
                blocks[table[a]]['slots'][r]=token
            for a,physical in enumerate(table):
                blocks[physical]['refs']+=1
                positions='、'.join(map(str,range(a*2,min(n,a*2+2))))
                blocks[physical]['reads'].append(name+' 的位置 '+positions)
        valid=40*sum(x is not None for block in blocks for x in block['slots'])
        size=80*sum(b['refs']>0 for b in blocks)
        assert observed['blocks']==blocks and observed['requests']==requests
        assert observed['bytes']==size and observed['valid']==valid
        cases[str(i)]=dict(requests=requests,blocks=blocks,bytes=size,valid=valid)
    assert cases['5']==cases['6'] and cases['7']['blocks'][1]['refs']==0
    assert cases['7']['blocks'][2]['refs']==1 and not cases['8']['bytes']
    return cases


def paged(report):
    # Recompute Q and its position rotation. Read archived K/V through a non-contiguous table.
    cfg=report['config']
    weights=report['weights']
    add=math.fsum
    dot=lambda a,b:add(x*y for x,y in zip(a,b,strict=True))
    top=report['cache']
    count=visits=0
    maximum=prob_error=0.0
    example=None
    for order in permutations(range(4)):
        table=list(order)
        for batch in range(2):
            slots=[[None,None] for _ in range(4)]
            for i in range(7):
                page=table[i//2]
                slots[page][i%2]=(i,[(top['key'][batch][g][i],top['value'][batch][g][i]) for g in (0,1)])
            assert slots[table[3]][1] is None
            for t,x in enumerate(report['inputs'][batch]):
                merged=[]
                for h in range(4):
                    q=[dot(w,x) for w in weights['q'][h*4:(h+1)*4]]
                    for i in (0,2):
                        a,b=q[i:i+2]
                        angle=t*cfg['rope_base']**(-i/4)/cfg['rope_scale']
                        c,s=math.cos(angle),math.sin(angle)
                        q[i:i+2]=[a*c-b*s,a*s+b*c]
                    parts=[]
                    logits={}
                    for physical in sorted(table[:t//2+1]):
                        rows=[]
                        for cell in slots[physical]:
                            if cell is None or cell[0]>t:continue
                            j,values=cell
                            k,v=values[h//2]
                            logits[j]=dot(q,k)/2
                            rows.append((logits[j],v))
                        assert rows
                        peak=max(z for z,_ in rows)
                        scale=[math.exp(z-peak) for z,_ in rows]
                        u=[add(e*v[i] for e,(_,v) in zip(scale,rows)) for i in range(3)]
                        parts.append((peak,add(scale),u))
                    assert sorted(logits)==list(range(t+1))
                    m=max(v[0] for v in parts)
                    masses=[math.exp(s-m)*z for s,z,_ in parts]
                    denom=add(masses)
                    out=[add(math.exp(s-m)*u[i] for s,_,u in parts)/denom for i in range(3)]
                    merged.extend(out)
                    got=[math.exp(logits[i]-m)/denom if i<=t else 0 for i in range(7)]
                    ref=report['probabilities'][batch][h][t]
                    prob_error=max(prob_error,max(abs(g-r) for g,r in zip(got,ref,strict=True)))
                    visits+=1
                    if table==[2,0,3,1] and (batch,t,h)==(0,6,0):
                        example=dict(table=table,masses=[masses[p]/denom for p in table],correct=out[0],
                                     wrong=add(v[0]/z for _,z,v in parts)/len(parts))
                for row,target in zip(weights['o'],report['output'][batch][t],strict=True):
                    maximum=max(maximum,abs(dot(row,merged)-target))
                    count+=1
    assert count==2016 and visits==1344 and prob_error<1e-12 and maximum<1e-12
    assert abs(example['correct']-example['wrong'])>.03
    return dict(layouts=24,queries=visits,outputs=count,max_output=maximum,max_prob=prob_error,example=example)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    book,report=attention()
    cases=ownership()
    assert Fraction(2+36,2+4)==Fraction(19,3)
    assert (Fraction(2,2)+Fraction(36,4))/2==5 and Fraction(2+36,2+4+1)==Fraction(38,7)
    assert [([4,1,6][j//3],j%3) for j in [0,2,3,6]]==[(4,0),(4,2),(1,0),(6,0)]
    save(SELF,dict(**book,pages={PAGE:digest(ROOT/PAGE)},cases=cases,numeric=paged(report)))
