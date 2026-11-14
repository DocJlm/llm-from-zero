"""Recompute the aggregation diagram and read the three finite statistics in ACL Table 3."""
import hashlib
import json
from pathlib import Path
import fitz
from decimal import Decimal
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
manifest=json.loads((ROOT/'research/manifests/pairrm-20261114.json').read_bytes())
source=next(f for f in manifest['files'] if f['path'].endswith('.pdf'))
pdf=ROOT/manifest['snapshot']/source['path']
assert hashlib.sha256(pdf.read_bytes()).hexdigest()==source['sha256']
with fitz.open(pdf) as doc:
    raw=doc[5].get_text()
    table=doc[7].get_text().split('Ranking Methods',1)[1].split('Table 3:')[0]
    cells=[Decimal(x) for x in re.findall(r'(?m)^[-−]?\d+\.\d{2}$',raw.replace('−','-'))]
assert len(cells)==25
matrix=[cells[i:i+5] for i in range(0,25,5)]
scores=[sum(matrix[i])-sum(row[i] for row in matrix) for i in range(5)]
wins=[sum(v>0 for v in matrix[i])+sum(row[i]<0 for row in matrix) for i in range(5)]
assert sorted(range(5),key=lambda i:-scores[i])==[4,3,0,2,1]
assert wins==[4,0,2,8,6]
names=['Random','BLEU','Rouge2','BERTScore','BLEURT','BARTScore','MLM-Scoring','SimCLS','SummaReranker','PairRanker']
values={}
for name in names:
    match=re.search(r'(?m)^'+name+r'\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)',table)
    assert match,name
    values[name]=list(match.groups())
assert values['PairRanker']==['46.98','44.98','27.52']
result=dict(pages=[5,6,8],figure4_matrix=[[str(x) for x in row] for row in matrix],
            max_logits=list(map(str,scores)),max_wins=wins,table3_metrics=['Pearson','Spearman','Footrule'],table3=values)
(HERE/'paper.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result['max_logits'],wins)
