"""Read numbers from the pinned PDF text layer and compare paired printed results."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

import fitz

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
source=json.loads((ROOT/'research/manifests/microsoft-phi-vision-routing-20261114.json').read_bytes())
pdf=ROOT/source['snapshot']/source['paper']['path']
assert sha256(pdf.read_bytes()).hexdigest()==source['paper']['sha256']
with fitz.open(pdf) as doc:
    ablation=doc[3].get_text().split('V*Bench\n')[-1]
    stage=doc[4].get_text().split('Training samples\n')[-1].strip().splitlines()
    mixture=doc[7].get_text().split('ScreenSpot-V2\n',1)[1].split('To supplement',1)[0]

resolution_rows=[]
for match in re.finditer(r'(?m)^(Dynamic-S2|Multi-crop|Multi-crop with S2|Dynamic resolution)\n(\d+)\n((?:\d+\.\d+\n?){4})',ablation):
    method,limit,scores=match.groups()
    resolution_rows.append(dict(method=method,limit=int(limit),scores=scores.split()))
assert len(resolution_rows)==5
def differences(new,old):
    return [str(Decimal(b)-Decimal(a)) for b,a in zip(new,old,strict=True)]
resolution_delta=differences(resolution_rows[-1]['scores'],resolution_rows[-2]['scores'])
assert resolution_delta==['-0.3','-1.8','8.3','4.7']
assert stage[3]=='Training tokens'
assert sum(Decimal(x[:-1]) for x in stage[:3])==Decimal('68.0')
assert sum(Decimal(x[:-1]) for x in stage[4:7])==Decimal('201.9')
lines=mixture.strip().splitlines()
assert len(lines)==42
rows=[lines[i:i+7] for i in range(0,len(lines),7)]
for general,math,cua,total,*scores in rows:
    assert general=='1M' and Decimal('1')+(Decimal(math[:-1])+Decimal(cua[:-1]))/1000==Decimal(total[:-1])
pairs=[]
for cua in ('450K','850K'):
    lo,hi=sorted((r for r in rows if r[2]==cua),key=lambda r:int(r[1][:-1]))
    assert lo[1]=='150K' and hi[1]=='450K'
    pairs.append(dict(cua=cua,delta=differences(hi[-3:],lo[-3:])))
assert [r['delta'] for r in pairs]==[['1.3','-1.4','0.1'],['-0.7','1.6','3.1']]
out=dict(pages=[4,5,8],resolution_metrics=['MathVista','ScreenSpot','ScreenSpot-Pro','V*Bench'],
         resolution_rows=resolution_rows,dynamic_3600_minus_2048=resolution_delta,
         stage_samples=stage[:3],stage_tokens=stage[4:7],
         mixture_columns=['general','math','CUA','total','MMMU-CoT','MathVista','ScreenSpot-V2'],
         mixture_rows=rows,threefold_math_deltas=pairs)
(HERE/'vision-tables.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print(resolution_delta,pairs)
