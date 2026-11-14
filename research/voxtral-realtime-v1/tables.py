"""Recalculate the four macro error rates from rounded task and language cells."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for name in ('intake', 'serving'):
    manifest = json.loads((ROOT / f'research/manifests/voxtral-realtime-{name}-20261114.json').read_bytes())
    folder = ROOT / manifest['snapshot']
    for file, ref in manifest['files'].items():
        raw = (folder / file).read_bytes()
        assert len(raw) == ref['bytes'] and sha256(raw).hexdigest() == ref['sha256'], file
html = BeautifulSoup((folder / 'report-v1.html').read_bytes(), 'html.parser')


def rows(number):
    table = html.find(id='A1.T' + str(number))
    for tr in table.select('tr')[1:]:
        cells = [c.get_text(' ', strip=True) for c in tr.select('td,th')]
        if len(cells) < 4:
            continue
        if len(cells) == width[number] + 3:
            model = cells.pop(0)
        delay, *values, avg = cells
        assert len(values) == width[number]
        yield model, delay, values, avg


width = {5: 10, 6: 4, 7: 13, 8: 13}
result = {}
missing = 0
for number in width:
    for model, delay, values, avg in rows(number):
        if avg == '—':
            assert '—' in values
            missing += 1
            continue
        scores = list(map(Decimal, values[1:] if number == 8 else values))
        mean = sum(scores) / len(scores)
        group = ('english_short', 'english_long', 'fleurs', 'mcv')[number-5]
        item = dict(n=len(scores), mean=str(round(mean, 5)), printed=avg,
                    difference=str(round(mean-Decimal(avg), 5)))
        if number == 8:
            item['all_thirteen'] = str(round(sum(map(Decimal, values)) / 13, 5))
        result.setdefault(model+' / '+delay, {})[group] = item

main = html.find(id='S5.T3')
for tr in main.select('tr')[2:]:
    cells = [c.get_text(' ', strip=True) for c in tr.select('td,th')]
    if len(cells) < 5:
        continue
    if len(cells) == 6:
        model = cells.pop(0)
    delay, *values = cells
    groups = result[model+' / '+delay]
    for group, printed in zip(('english_short','english_long','fleurs','mcv'), values, strict=True):
        if printed != '—':
            assert groups[group]['printed'] == printed
out = dict(printed_inputs='Appendix Tables 5-8, checked against Table 3', scores=result,
           unavailable_means=missing, means=sum(map(len, result.values())))
(HERE / 'table-results.json').write_bytes((json.dumps(out, indent=2, ensure_ascii=False)+'\n').encode())
print(out['means'], missing)
print([(name, group, row['difference']) for name, cols in result.items()
       for group, row in cols.items() if abs(Decimal(row['difference'])) > Decimal('0.01')])
