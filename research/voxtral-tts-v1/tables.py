"""Check preference denominators, published deltas and serving arithmetic."""
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for name in ('intake', 'figures-code'):
    m = json.loads((ROOT/f'research/manifests/voxtral-tts-{name}-20261114.json').read_bytes())
    folder = ROOT/m['snapshot']
    for file, item in m['files'].items():
        raw = (folder/file).read_bytes()
        assert len(raw) == item['bytes'] and sha256(raw).hexdigest() == item['sha256'], file
doc = BeautifulSoup((folder/'report.html').read_bytes(), 'html.parser')


def rows(table):
    return [[cell.get_text(' ', strip=True) for cell in tr.select('td,th')] for tr in doc.find(id=table).select('tr')]


wins = {lang: D(p) for lang, p in rows('S4.T5')[1:]}
micro = wins.pop('Overall')
assert len(wins) == 9 and micro == D('68.4') and wins['Dutch'] == D('49.4')
macro = sum(wins.values())/len(wins)
t3 = {r[0]:r[1:] for r in rows('S4.T3') if len(r)==10 and r[0]!='Task'}
deltas = []
for row in rows('S5.T6'):
    if row[0] not in t3:
        continue
    lang, before, after, pre_mos, post_mos = row
    def delta(source, cell):
        value, printed_delta = cell.split()
        diff = D(value)-D(source)
        assert abs(diff-D(printed_delta.strip('()'))) <= D('.01')
        return value, str(diff), printed_delta
    wer = delta(before, after)
    mos = delta(pre_mos, post_mos)
    assert (wer[0], mos[0]) == (t3[lang][0], t3[lang][3])
    deltas.append(dict(task=lang, wer=wer, utmos=mos))
assert len(deltas)==10
assert [v['task'] for v in deltas if D(v['wer'][1])>0]==['Hindi']
assert all(D(v['utmos'][1])>0 for v in deltas)
_, eager, graph = rows('S6.T7')
drop = 1-D(graph[1].split()[0])/D(eager[1].split()[0])
rtf_ratio = D(eager[2])/D(graph[2])
concurrent = rows('S6.T8')[1:]
throughput_ratio = D(concurrent[-1][3])/D(concurrent[0][3])
result = dict(scope='Recalculated from rounded paper cells. Individual ballots, tie counts and raw timing runs unavailable here.',
              win_percent={k:str(v) for k,v in wins.items()}, micro_printed=str(micro),
              macro_from_printed=str(round(macro,5)), dpo_deltas=deltas,
              relative_latency_reduction_percent=str(round(100*drop,3)),
              rtf_speed_ratio=str(round(rtf_ratio,4)), throughput_ratio_32_over_1=str(round(throughput_ratio,4)))
(HERE/'table-results.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result['macro_from_printed'], len(deltas), result['relative_latency_reduction_percent'])
