"""Check table 3 arithmetic, both flowcharts, exercises and the linked Lab65 evidence."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction as F
from importlib import import_module
from itertools import product
from pathlib import Path
import re
from part11_proof import ROOT,COURSE,digest,read,save
replay=import_module('part11-replay-65-20261229')
SELF=Path(__file__).resolve()
PAGE=COURSE+'reasoning-model-pipeline.md'
ORIGIN={'Zero':'V3-Base','Dev1':'V3-Base','Dev2':'Dev1','Dev3':'V3-Base','R1':'Dev3'}


def table(page):
    rows=re.findall(r'^\| (?:AIME 2024 pass@1|GPQA Diamond pass@1|IFEval Prompt Strict|AlpacaEval 2.0 LC胜率) \| (.*) \|$',page,re.M)
    values=[[int(Decimal(x)*10) for x in r.split(' | ')] for r in rows]
    assert values==[[779,590,740,781,798],[758,661,707,712,715],
                    [466,717,720,781,833],[247,501,558,621,876]]
    assert sum([395285,211129,10124,10395,177812])==804745
    columns=dict(zip(ORIGIN,zip(*values),strict=True))
    return [[a,b,ORIGIN[a],ORIGIN[b],*[y-x for x,y in zip(columns[a],columns[b],strict=True)]]
            for a,b in product(ORIGIN,repeat=2)]


def lineage(page):
    r1,olmo=re.findall(r'```mermaid\n(.*?)\n```',page,re.S)
    def edges(diagram,op):
        pattern=r'^  (\w+)(?:\[.*?\])? '+re.escape(op)+r'(?:\|[^|]+\|)? (\w+)'
        return re.findall(pattern,diagram,re.M)
    weight=edges(r1,'-->')
    data=edges(r1,'-.->')
    assert weight==[('B','Z'),('B','D1'),('D1','D2'),('B','D3'),('D3','R')]
    assert data==[('Z','C'),('C','D1'),('D2','RD'),('V','GD'),('RD','M'),('GD','M'),('M','D3')]
    other=edges(olmo,'-->')
    assert other==[('B','TS'),('TS','TD'),('TD','TR'),('TS','IS'),('IS','ID'),('ID','IR'),('B','Z')]
    assert 'MiMo-7B-Base ──直接RL──> RL-Zero' in page and 'MiMo-7B-Base ──SFT──> SFT模型 ──RL──> RL模型' in page
    return dict(weights=weight,materials=data,olmo=other)


def examples():
    keep=[''.join(k for k,(answer,cn,steps) in zip('ABCD',[(24,1,0),(29,1,1),(29,1,0),(29,0,1)])
                  if answer==29 and (i<1 or cn) and (i<2 or steps)) for i in range(3)]
    assert keep==['BCD','BC','B']
    gold=[29,12,7]
    pool=[[29,24,24,None],[12,12,9,9],[5,5,8,None]]
    hits=[answers.count(y) for answers,y in zip(pool,gold)]
    winners=[]
    for answers in pool:
        counts=Counter(y for y in answers if y is not None)
        winners.append(min(counts,key=lambda y:(-counts[y],y)))
    assert hits==[1,2,0] and winners==[24,9,5]
    return dict(keep=keep,hits=hits,votes=winners,average=str(F(sum(hits),12)),
                coverage=str(F(sum(bool(k) for k in hits),3)),selected=sum(x==y for x,y in zip(gold,winners)))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    page=(ROOT/PAGE).read_text('utf8')
    trace=replay.SELF.with_suffix('.json')
    prior=read(trace)
    assert prior['driver']==digest(replay.SELF) and prior['released']
    with replay.unpack() as (top,archive,sources):
        assert sources==prior['sources'] and archive==prior['archive']
        samples=read(top/replay.REF/'main/report.json')['rollouts']
        assert prior['matched']['main']['rollouts']==replay.key(samples)
        assert samples[4]['rewards'][-4:]==[0,1,1,0]
        assert samples[4]['advantages'][-4:]==[-.5,.5,.5,-.5]
    save(SELF,dict(archive=archive,sources=sources,replay=digest(trace),pages={PAGE:digest(ROOT/PAGE)},
                   cases=table(page),diagrams=lineage(page),examples=examples()))
