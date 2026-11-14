"""Reconstruct integer success counts consistent with Phi-1 Table 3's displayed rounding."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import fitz

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
manifest=json.loads((ROOT/'research/manifests/microsoft-phi-textbooks-20261114.json').read_bytes())
entry=next(e for e in manifest if e['version']=='2306.11644v2')
raw=(ROOT/entry['snapshot']).read_bytes()
assert sha256(raw).hexdigest()==entry['sha256']
with fitz.open(stream=raw,filetype='pdf') as pdf:
    words=pdf[12].get_text('words')
data={}
for x,y,_,__,word,*_ in words:
    if 404<y<545 and 225<x<445 and (word.isdigit() or word.endswith('%')):
        data.setdefault(round(y),[]).append((x,word))
groups=[]
labels=['original','retrained_pruned','starcoder_prompted']
rows=sorted(data.items())
assert len(rows)==12
for i,threshold in enumerate(['0.95','0.9','0.85','0.8']):
    parts=[]
    for kind,(y,items) in zip(('similar','non_similar','all'),rows[3*i:3*i+3],strict=True):
        cells=[s for _,s in sorted(items)]
        assert len(cells)==4
        n=int(cells[0])
        scores={}
        for label,cell in zip(labels,cells[1:],strict=True):
            pct=Decimal(cell.removesuffix('%'))
            # Allow either tie convention at the last printed decimal.
            candidates=[k for k in range(n+1) if abs(Decimal(100)*k/n-pct)<=Decimal('0.05')]
            if len(candidates)!=1: raise ValueError((n,cell,candidates))
            scores[label]=dict(percent=cell,consistent_count=candidates[0])
        parts.append(dict(group=kind,n=n,scores=scores))
    assert parts[0]['n']+parts[1]['n']==parts[2]['n']==164
    for label in labels:
        assert sum(p['scores'][label]['consistent_count'] for p in parts[:2])==parts[2]['scores'][label]['consistent_count']
    groups.append(dict(threshold=threshold,rows=parts))
(HERE/'pruning-table.json').write_bytes((json.dumps(dict(pdf=entry['version'],page=13,table=3,groups=groups),indent=2)+'\n').encode())
print([(g['threshold'],[(p['n'],p['scores']['retrained_pruned']['consistent_count']) for p in g['rows']]) for g in groups])
