"""Reconcile the two count columns in Table 1 of the fixed PDF with the annotation counts."""
from hashlib import sha256
import json
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
m = json.loads((ROOT/'research/manifests/screenspot-pro-paper-20261114.json').read_bytes())
data = (ROOT/m['snapshot']).read_bytes()
assert sha256(data).hexdigest()==m['sha256']
with fitz.open(stream=data,filetype='pdf') as doc:
    assert len(doc)==m['pages']
    words=doc[3].get_text('words')
    prose=' '.join(doc[4].get_text().split())
    assert '62.6%' in prose and '0.07%' in prose
columns=[]
for left,right in [(489,499),(509,518)]:
    values=sorted((round(w[1],1),int(w[4])) for w in words if left<=w[0]<right and 90<=w[1]<328 and w[4].isdigit())
    columns.append(values)
rows=[]
for (y,icons),(y2,texts) in zip(*columns,strict=True):
    assert y==y2
    rows.append(dict(page_y=y,icons=icons,texts=texts))
assert len(rows)==26
counts=json.loads((HERE/'annotations.json').read_bytes())
totals={k:sum(r[k] for r in rows) for k in ('icons','texts')}
assert totals==dict(icons=counts['types']['icon'],texts=counts['types']['text'])
check=dict(pdf_page=4,table=1,rows=rows,totals=totals,derived_text_percent=100*totals['texts']/sum(totals.values()),
           prose_page=5,prose_text_percent=62.6,prose_mean_box_area_percent=0.07,
           annotation_mean_box_area_percent=counts['box_area_as_percent_of_image']['mean'])
(HERE/'paper-table.json').write_bytes((json.dumps(check,indent=2)+'\n').encode())
print(totals,check['derived_text_percent'])
