"""Compare the category roster, reported rows and language columns in the pinned v2 HTML."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
m = json.loads((HERE.parent/'manifests/moderation-shieldstral-20261114.json').read_bytes())
src = next(r for r in m['files'] if r['file']=='shieldstral-v2.html')
raw = (ROOT/m['snapshot']/src['file']).read_bytes()
assert sha256(raw).hexdigest()==src['sha256']
doc = BeautifulSoup(raw,'html.parser')


def rows(ident):
    return [[c.get_text(' ',strip=True) for c in tr.select('th,td')] for tr in doc.find(id=ident).select('tr')]


def normalize(text):
    return text.split(': ',1)[-1].replace('⋆','').strip().casefold()


roster = rows('A2.T9')[1:]
parents, groups, leaves = ({normalize(r[i]) for r in roster if r[i]} for i in (0,1,3))
assert (len(parents),len(groups),len(leaves))==(12,26,52)
assert len({r[2] for r in roster})==52
membership = parents | groups | leaves
table = [r for r in rows('A4.T12')[1:] if len(r)==11]
names = {normalize(r[0]) for r in table}
assert membership-names=={'drug operations'} and not names-membership
unscored = [normalize(r[0]) for r in table if all(v=='—' for v in r[1:])]
assert unscored==['physical property']
assert len(table)==89 and sum(r[-1]!='—' for r in table)==88
langs = {}
for row in rows('A1.T8')[1:]:
    if row[0] in ('Prompt Classification','Response Classification'):
        section = row[0]
        langs[section] = {}
    elif len(row)==11:
        langs[section][row[0]] = float(row[-1])
assert all(len(v)==11 for v in langs.values())
assert [langs[k]['Id'] for k in langs]==[55.5,94.1]
charts = dict(text_overall=84.9, refusal=[90.3,94.6,89.5], refusal_overall=91.5,
              adaptability=dict(precision=93.2,recall=89.6,f1=91.3),
              multimodal=[97.7,81.8,72.0],multimodal_overall=83.8)
for key in ('refusal','multimodal'):
    assert round(sum(charts[key])/3,1)==charts[key+'_overall']
result = dict(source_sha256=src['sha256'], chart_values='Read from report figures 5–8; not rerun.',
              charts=charts, roster=dict(superclasses=len(parents),subcategories=len(groups),leaves=len(leaves)),
              appendix_d_rows=len(table), numeric_rows=len(table)-len(unscored),
              absent_names=sorted(membership-names),unscored=unscored, languages=langs)
(HERE/'report-check.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print('90 named categories, 89 table rows, 88 numeric Shieldstral scores and 22 language entries checked.')
