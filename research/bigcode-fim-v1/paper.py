"""Read the six FIM rows from the pinned PDF and compare reported language-specific scores."""
from hashlib import sha256
from decimal import Decimal
from pathlib import Path
import json
import re
import fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/bigcode-fim-20261115.json').read_bytes())
paper = manifest['paper']
path = ROOT/manifest['snapshot']/paper['path']
assert sha256(path.read_bytes()).hexdigest()==paper['sha256']
with fitz.open(path) as doc:
    assert len(doc)==61
    page = doc[30].get_text().split('7.6\n')[0]
    setup = doc[29].get_text().split('7.5\n')[-1]
    assert all(fragment in setup for fragment in ['20 completions','0.2','0.95','mean exact match'])
models = ['StableCode-3B','StarCoder2-3B','StarCoder2-7B','CodeLlama-13B','StarCoderBase-15B','StarCoder2-15B']
table = {}
for name in models:
    match = re.search(r'(?m)^'+re.escape(name)+r'\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)', page)
    assert match, name
    table[name] = list(match.groups())
delta = [str(Decimal(a)-Decimal(b)) for a,b in zip(table['StarCoder2-7B'],table['StarCoder2-15B'],strict=True)]
assert delta==['20.6','22.8','12.7']
report = dict(pages=[16,30,31],table=16,languages=['Java','JavaScript','Python'],scores=table,
              metric='mean exact match',samples=20,temperature=0.2,top_p=0.95,
              seven_minus_fifteen_points=delta)
(HERE/'paper.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print(delta)
