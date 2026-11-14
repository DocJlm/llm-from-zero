"""Compare selected legible figure labels with the corresponding pinned result-table cells."""
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((HERE.parent/'manifests/granite41-42-20261114.json').read_bytes())
snapshot = ROOT/manifest['snapshot']


def verified(entry):
    b = (snapshot/entry['file']).read_bytes()
    assert len(b)==entry['bytes'] and sha256(b).hexdigest()==entry['sha256']
    return b


for entry in manifest['blog_figures']:
    verified(entry)
observations = {'4.1':{'BFCL v3':['60.8','68.3','73.7'],'IFEval Avg':['82.1','87.1','89.7']},
                '4.2':{'τ³-bench':['51.0','66.3','68.0'],'BFCL (v4)':['52.4','50.3','61.4'],
                       'ProfBench':['32.1','41.2','42.9'],'AIME25':['78.3','86.7','89.2'],
                       'HMMT Feb25':['66.7','78.3','89.2']}}
output = {}
for v in observations:
    entry = next(e for e in manifest['official_blogs'] if v in e['file'])
    root = BeautifulSoup(verified(entry),'html.parser').select_one('div.blog-content h2').parent
    tables = root.select('table')
    assert len(tables)==7 and len(root.select('img[src]'))=={'4.1':8,'4.2':6}[v]
    last = {}
    for tr in tables[-1].select('tr'):
        cells = [c.get_text(' ',strip=True) for c in tr.select('th,td',recursive=False)]
        if len(cells)>=4: last[cells[0]]=cells[-3:]
    for metric,plotted in observations[v].items():
        table = last[metric]
        rounded = [str(Decimal(s).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)) for s in table]
        output[v+' '+metric]=dict(plot=plotted,table=table,match_1dp=[x==y for x,y in zip(rounded,plotted)])
assert output['4.1 IFEval Avg']['match_1dp']==[False,True,True]
assert output['4.2 τ³-bench']['match_1dp']==[False,False,False]
assert all(all(r['match_1dp']) for name,r in output.items() if name not in ('4.1 IFEval Avg','4.2 τ³-bench'))
(HERE/'blog-comparison.json').write_bytes((json.dumps(output,ensure_ascii=False,indent=2)+'\n').encode())
print('Checked 21 plotted values from selected groups against pinned tables.')
