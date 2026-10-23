from pathlib import Path
from fractions import Fraction as F
from math import comb
import json
D=Path(__file__).resolve().parent
rows=[]
cdf=[F(sum(comb(20,j) for j in range(i+1)),2**20) for i in range(21)]
for k in range(1,101):
    pmf=[cdf[i]**k-(cdf[i-1]**k if i else 0) for i in range(21)];assert sum(pmf)==1
    rows.append({'k':k,'pmf':[float(v) for v in pmf],'mean':float(sum(F(i,20)*p for i,p in enumerate(pmf))),'tail':float(sum(pmf[15:]))})
times=[]
for a in [1,20,313,600]:
    for b in [1,150,228,250,600]:times.append({'old':a/10,'new':b/10,'speed':float(F(a,b)-1),'time':float(F(a-b,a)),'saved':float(F(a-b,10))})
(D/'arithmetic-reference.json').write_text(json.dumps({'scope':'Python Fraction exactreference,notmodelmeasurements','selection':rows,'denominators':times},indent=2)+'\n',encoding='utf8');print({'K':100,'probability_bins':2100,'time_pairs':20})
