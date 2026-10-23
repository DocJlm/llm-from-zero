from pathlib import Path
from fractions import Fraction as F
from itertools import combinations,product
import json,math
D=Path(__file__).resolve().parent
scores=[[9,1,7,0,2,8,1,0,6,1,4,99],[1,0,0,8,3,1,2,0,7,6,5,99]]
rows=[]
for bs,k,q,g,wrong in product([2,3,4],[1,2,3],range(12),range(2),[False,True]):
    current=q//bs;last=(11 if wrong else q)//bs
    blocks=list(range(last+1));number=min(k,len(blocks));sc={b:max(scores[g][i] for i in range(b*bs,min((b+1)*bs,12)) if wrong or i<=q) for b in blocks}
    choices=[c for c in combinations(blocks,number) if current in c]
    chosen=min(choices,key=lambda c:(-sum(sc[b] for b in c),c))
    visible=sum(1 for b in chosen for i in range(b*bs,min((b+1)*bs,12)) if i<=q)
    rows.append({'input':{'blockSize':bs,'topk':k,'query':q,'group':g,'allowFuture':wrong},'selected':list(chosen),'visibleTokens':visible,'futureSlots':sum(b>current for b in chosen)})
means=[];conditional=[]
for a,b in product([1,5,20,50,90,99],repeat=2):
    p,q=F(a,100),F(b,100);odds=math.sqrt(float(p*q/((1-p)*(1-q))))
    means.append({'a':a,'b':b,'correct':float((p+q)/2),'wrong':odds/(1+odds)})
    conditional.append({'a':a,'b':b,'correct':float(F(11,18)),'wrong':float((p*F(8,9)+q*F(1,3))/(p+q))})
merges=[{'ratio':r,'correct':float(F(10*r,1+r)),'wrong':5,'weights':[float(F(1,1+r)),float(F(r,1+r))]} for r in range(1,21)]
(D/'arithmetic-reference.json').write_text(json.dumps({'scope':'Independent exhaustive subset optimization andFraction first-principles probabilities;not model measurements','blocks':rows,'means':means,'conditional':conditional,'merges':merges},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'exhaustive_block_settings':len(rows),'teacher_settings':len(means),'conditional_settings':len(conditional),'merge_settings':len(merges)}))
