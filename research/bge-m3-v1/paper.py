"""Inspect printed per-language means in v5 Table 1; retain candidate pools separately."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import fitz

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
manifest=json.loads((ROOT/'research/manifests/bge-m3-20261114.json').read_bytes())
pdf=ROOT/manifest['snapshot']/'2402.03216v5.pdf'
assert hashlib.sha256(pdf.read_bytes()).hexdigest()==next(x['sha256'] for x in manifest['files'] if x['path']==pdf.name)
with fitz.open(pdf) as doc:
    p6=doc[5].get_text()
    p9=doc[8].get_text()
languages=p6.split('Avg\n',1)[1].split('Baselines')[0].split()
assert len(languages)==18
body=p6.split('M3-Embedding (Our Work)')[1].split('Table 1:')[0]
groups=re.findall(r'(Dense\+Sparse|Dense|Sparse|Multi-vec|All)\s+([\d.\s]+)',body)
assert len(groups)==5
rows=[]
for name,raw in groups:
    mean,*vals=map(Decimal,raw.split())
    assert len(vals)==18
    computed=sum(vals)/len(vals)
    assert abs(computed-mean)<=Decimal('.1')
    rows.append(dict(method=name,printed_mean=str(mean),mean_of_displayed=round(float(computed),5),
                     scores=dict(zip(languages,map(str,vals),strict=True))))
section=p9.split('Table 5:')[0]
scores=re.findall(r'(?m)^(Dense|Sparse|Multi-vec)\s*\n([0-9.]+)',section)
assert len(scores)==6,scores
ablation={k:str(Decimal(x)-Decimal(y)) for (k,x),(k2,y) in zip(scores[:3],scores[3:],strict=True) if k==k2}
assert ablation=={'Dense':'0.5','Sparse':'17.2','Multi-vec':'1.2'}
out=dict(pages=[4,6,9],metric='MIRACL dev nDCG@10, printed scale',rows=rows,
         teacher_minus_no_teacher=ablation,all_pool='top 200 dense',dense_sparse_pool='union of top 1000 per branch')
(HERE/'paper.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print(ablation)
