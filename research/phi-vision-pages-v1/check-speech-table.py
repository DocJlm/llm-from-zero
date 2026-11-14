"""Recover eight subgroups per corpus in Table 4 and audit displayed macro averages."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import fitz

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
manifest=json.loads((ROOT/'research/manifests/microsoft-phi-input-processors-20261114.json').read_bytes())
paper=manifest['paper']
source=ROOT/manifest['snapshot']/paper['path']
assert sha256(source.read_bytes()).hexdigest()==paper['sha256']
with fitz.open(source) as doc:
    lines=doc[12].get_text().splitlines()
models=['Phi-4-Multimodal','canary','WhisperV3','SeamlessM4T','Qwen2-audio','Gemini','GPT-4o']
out=[]
for corpus in ('CV15','FLEURS','OpenASR'):
    i=lines.index(corpus)+1
    rows=[lines[i+8*j:i+8*(j+1)] for j in range(9)]
    assert all(len(row)==8 for row in rows) and rows[-1][0]=='Average'
    for col,model in enumerate(models,1):
        entries={row[0]:row[col] for row in rows[:-1]}
        printed=rows[-1][col]
        row=dict(corpus=corpus,model=model,printed_parts=entries,printed_average=printed)
        if printed=='N/A':
            assert set(entries.values())=={'N/A'}
            row['mean_from_printed_parts']=None
        else:
            calc=sum(Decimal(x) for x in entries.values())/8
            row.update(mean_from_printed_parts=str(calc),printed_minus_computed=str(Decimal(printed)-calc))
        out.append(row)
(HERE/'speech-table.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print([(r['corpus'],r['model'],r['printed_minus_computed']) for r in out if r.get('mean_from_printed_parts') and abs(Decimal(r['printed_minus_computed']))>Decimal('.01')])
