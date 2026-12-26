"""Prove the four depth-three ties and recompute the displayed nDCG claims at 70-digit precision."""
from decimal import Decimal,localcontext
from fractions import Fraction
from itertools import permutations,combinations
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
NAME='rank-gain-20261227'
REPORT=SELF.with_name(NAME+'.json')
PAPER=ROOT/'research/bge-m3-v1/paper.json'
WEIGHTS=SELF.with_name(NAME+'-miracl.json')
LESSON=ROOT/'docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md'


def read(p):return json.loads(p.read_bytes())
def sha(b):return sha256(b).hexdigest()
def mark(path):return sha(path.read_bytes())


def inspect():
    reported=read(REPORT)
    grades=reported['grades']
    values=read(WEIGHTS)
    assert values['table']==mark(PAPER)
    assert set(grades)==set('ABCD')
    orders=[''.join(p) for p in permutations('ABCD')]
    calc={}
    error=Decimal(0)
    discount=[Decimal(2).ln()/Decimal(i).ln() for i in range(2,6)]
    for key,g in [('linear',grades),('exp2_minus_one',{k:2**v-1 for k,v in grades.items()})]:
        def raw(seq,k):
            return sum(g[doc]*d for doc,d in zip(seq[:k],discount[:k],strict=True))
        for k in range(1,5):
            ideal=max(raw(s,k) for s in orders)
            assert ideal==raw('ABCD',k)
            for s in orders:
                num=raw(s,k)/ideal
                calc[s,k,key]=num
                error=max(error,abs(Decimal(str(reported['scores'][s][str(k)][key]))-num))
    assert error<Decimal('1e-14')
    ties=[]
    common=[]
    gaps=[]
    flips=0
    def direction(seq,other,key):
        gap=calc[seq,3,key]-calc[other,3,key]
        if abs(gap)<Decimal('1e-60'):return 0
        gaps.append(abs(gap))
        return 1 if gap>0 else -1
    for a,b in combinations(orders,2):
        u=direction(a,b,'linear')
        v=direction(a,b,'exp2_minus_one')
        # Because log2(3) is irrational, matching integer grades in the
        # second position and matching twice-first plus third are necessary.
        code=lambda s:(grades[s[1]],2*grades[s[0]]+grades[s[2]])
        assert (not u)==(code(a)==code(b))
        if not u:ties.append([a,b,list(code(a))])
        assert v
        if u*v<0:
            flips+=1
            if set(a[:3])==set(b[:3]):common.append([a,b])
    assert flips==20 and len(ties)==4 and common==[['CDAB','DACB']]
    assert min(gaps)>Decimal('1e-12')
    code=LESSON.read_text('utf8').split('{#same-three}',1)[1].split('```python\n',1)[1].split('\n```',1)[0]
    proc=subprocess.run([sys.executable,'-B','-X','utf8','-c',code],capture_output=True,check=True)
    answer=proc.stdout.decode().splitlines()
    assert not proc.stderr and answer==[' '.join(f'{calc[s,3,g]:.6f}' for s in common[0])
                   for g in ['linear','exp2_minus_one']]
    scored=[]
    stats=values['stats']
    for src,candidate in zip(read(PAPER)['rows'],values['methods'],strict=True):
        assert src['method']==candidate['method']
        weights={'equal':{k:1 for k in stats},'weightedByQuery':{k:v['unique'] for k,v in stats.items()},
                 'weightedByJudgment':{k:v['rows'] for k,v in stats.items()}}
        pairs={}
        for col,factor in weights.items():
            q=sum(Fraction(src['scores'][k])*w for k,w in factor.items())/sum(factor.values())
            assert abs(Fraction(candidate[col])-q)<Fraction(1,10**24)
            pairs[col]=str(q)
        scored.append(dict(method=src['method'],values=pairs))
    return dict(driver=mark(SELF),comparison=mark(REPORT),weights=mark(WEIGHTS),states=len(calc),precision=70,
                largestDelta=str(error),closestNonTie=str(min(gaps)),ties=ties,flips=flips,sameThree=common,
                equality=str(Decimal('0.5')/(discount[1]-Decimal('0.5'))),snippet=sha(code.encode()),
                output=answer,averages=scored)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    with localcontext() as ctx:
        ctx.prec=70
        proof=inspect()
    dest=SELF.with_suffix('.json')
    if dest.exists():assert proof==read(dest)
    else:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(proof,f,indent=2)
            f.write('\n')
    print(proof['ties'],proof['largestDelta'],proof['closestNonTie'])
