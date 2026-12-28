"""Two length tables. Check the printed arithmetic without inferring missing methods."""
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from hashlib import sha256
import subprocess
import fitz

from part17_reader_zip import ROOT,HERE,digest,read,write
SELF=Path(__file__).resolve()
PIN='286773a70258c58658fae631707833ed9761decb'


def load(path,expected,index):
    pdf=ROOT/path
    assert digest(pdf)==expected
    with fitz.open(pdf) as doc:lines=doc[index-1].get_text().splitlines()
    return lines,dict(sha256=expected,page=index,lines=len(lines))


def mix():
    lines,ref=load('.references/hunyuan-dense-a13b-intake-v1/Hunyuan-A13B/report-arxiv-v1.pdf','2a559bd51425ae183081085412487b6cfadc27f44563c388b9204d8a87f39396',11)
    assert lines[:7]==['Model','RULER','Avg.','0-8K','8K-32K','32K-64K','64K-128K']
    rows=[]
    for start in range(7,31,6):
        name,*values=lines[start:start+6]
        printed,*columns=[Fraction(x)*10 for x in values]
        assert all(x.denominator==1 for x in columns+[printed])
        rows.append(dict(name=name,printed=int(printed),values=list(map(int,columns))))
    assert len(rows)==4
    def scores(weights):
        return [Fraction(sum(a*b for a,b in zip(weights,r['values'])),10*sum(weights)) for r in rows]
    def hits(nums):
        return [abs(v-r['printed']/Fraction(10))<Fraction(1,20) for v,r in zip(nums,rows)]
    cases=[]
    for weights in [[10,10,10,10],[13,12,8,7],[17,10,4,9]]:
        v=scores(weights)
        cases.append(dict(weights=weights,scores=list(map(str,v)),matches=hits(v)))
    assert [sum(x['matches']) for x in cases]==[1,4,4]
    same=[]
    for a,b,c in combinations(range(1,40),3):
        weights=[a,b-a,c-b,40-c]
        if max(weights)<=24 and all(hits(scores(weights))):same.append(weights)
    assert all(case['weights'] in same for case in cases[1:])
    return dict(source=ref,rows=rows,examples=cases,positiveSum40Cap24StrictInside=same)


def tokens():
    lines,ref=load('.references/hunyuan-turbos-primary-v1/TurboS/report-github.pdf','2193a6b9c8386018468bb3dde9e4ec05b6801f6eec8854520de71363651fbde3',16)
    assert lines[:8]==['Models','Average Output Tokens','DeepseekR1','2283.5','Qwen3-235B-A22B','2979.2','Hunyuan-TurboS','1207.8']
    text=' '.join(lines)
    assert all(k in text for k in ('6k evaluation','30% STEM','70% general','executed five times','52.8%','40.5%'))
    output=[]
    x=Fraction(lines[7])
    half=Fraction(1,20)
    for i in (2,4):
        y=Fraction(lines[i+1])
        output.append(dict(model=lines[i],ratio=str(x/y),percent=float(100*x/y),
                           low=float(100*(x-half)/(y+half)),high=float(100*(x+half)/(y-half))))
    assert 52.85<output[0]['low']<output[0]['high']<52.95
    assert 40.45<output[1]['low']<output[1]['high']<40.55
    return dict(source=ref,settings=dict(items=6000,stem=1800,other=4200,repetitions=5),comparisons=output)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    pages={}
    for model in ('a13b','turbos'):
        path='docs/zh-cn/papers/hunyuan-'+model+'.md'
        pages[path]=sha256(subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+path],cwd=ROOT)).hexdigest()
    result=dict(program=digest(SELF),author=PIN,pages=pages,table6=mix(),table5=tokens())
    print(result['table6']['examples'],result['table6']['positiveSum40Cap24StrictInside'],result['table5']['comparisons'])
    out=SELF.with_suffix('.json')
    if out.exists():assert read(out)==result
    else:write(out,result)
