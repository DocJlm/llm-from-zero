"""Check the isolated loss term, context identities and all 12 rows of Table 5."""
from fractions import Fraction as F
from itertools import product
from math import log
from pathlib import Path
import fitz,re
from paper_inputs_20261228 import save,digest
from selected_pages_20261228 import identity,inspect,source
from spatial_checks_20261228 import component

PIN='897dcd8fc1845b17bca2c1112c5b04f73040ec79'
SELF=Path(__file__).resolve()


def weights():
    tests=0
    for e,a in product((F(1,4),F(1,2),F(1),F(2),F(4)),(F(1,10),F(1),F(5))):
        optimum=a/e
        assert e-a/optimum==0
        for numerator in range(1,81):
            q=optimum*F(numerator,20)
            assert (e*q-a*log(q))>=(e*optimum-a*log(optimum))-1e-12
            tests+=1
    assert -log(1)>-log(10)>-log(100)
    return dict(positive=tests,zeroResidual='decreasing without bound if unconstrained')


def contexts():
    new=set(range(10,14))
    def merged(views):
        groups=[set(range(i-3,i))|{v} for i,v in enumerate(views,10)]
        assert all(len(group)==4 and max(group)<i for i,group in enumerate(groups,10))
        both=set.union(*groups)
        allowed=both-new
        assert allowed==set.union(*(g-new for g in groups))
        assert allowed=={7,8,9}|set(views)
        return sorted(both),sorted(allowed)
    sample=merged([1,1,4,4])
    assert sample==([1,4,7,8,9,10,11,12],[1,4,7,8,9])
    for refs in product(range(7),repeat=4):merged(refs)
    return dict(example=sample,choices=7**4)


def check_table(pdf):
    with fitz.open(pdf) as doc:
        s=' '.join(doc[26].get_text().split())
        assert 'their harmonic mean' in s
        block=s[s.index('SEVA [87]'):s.index('Table 6:')]
    values=[F(t) for t in re.findall(r'\d+\.\d{2}(?!\d)',block)]
    assert len(values)==48
    flags=[]
    for i in range(12):
        p,r,f,auc=values[4*i:4*i+4]
        upper=(p+r)/2
        # The nearest hundredth can move each quantity by 0.005 in either direction.
        gap=f-upper-F(1,100)
        if gap>0:flags.append([i+1,str(upper),str(gap)])
    assert flags==[[1,'6893/200','451/200'],[11,'4241/100','37/50']]
    return dict(rows=12,exceptions=flags)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    old='hunyuan-world-history-v1'
    new='hunyuan-world-primary-v1'
    refs=[inspect(old,'mirror-v1.pdf',{15:['point uncertainty','log']}),
          inspect(old,'mirror-v2.pdf',{16:['0.982 1.486','2.691 1.830']}),
          inspect(old,'play-v1.pdf',{5:['context forcing','4 chunks'],12:['3 chunks']}),
          inspect(old,'play-v2.pdf',{8:['2.80','3.80','16.0','24.0','8.57']}),
          inspect(new,'world2-v1.pdf',{27:['33.59 35.34 36.73','40.41 44.41 43.16']})]
    checks=dict(locators=identity(),refs=refs,weights=weights(),contexts=contexts(),
                table=check_table(source(new,'world2-v1.pdf')),doorway=component(PIN,'doorway-world'))
    save(SELF,PIN,["worldmirror","worldplay","hunyuan-world2"],checks)
    print(checks['table'],checks['doorway'])
