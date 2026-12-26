"""Read only the topic ID column. Keep aggregate counts and no questions."""
from pathlib import Path
import importlib,json,sys
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
SELF=Path(__file__).resolve()
if not __debug__:raise RuntimeError('Enable assertions')
m=importlib.import_module('rank-gain-20261227-miracl')
r=json.loads(m.SELF.with_suffix('.json').read_bytes())
db=m.items()
def check(lang):
    record=r['stats'][lang]['files']['topics']
    data=m.fetch(db[record['path']])
    assert sha256(data).hexdigest()==record['sha256']
    return set(line.split('\t',1)[0] for line in data.decode('utf8').splitlines())
with ThreadPoolExecutor(max_workers=3) as pool:
    result=Counter()
    for ids in pool.map(check,r['stats']):result.update(ids)
counts=Counter(result.values())
assert sum(result.values())==r['total']['unique']==13495 and len(result)==9372
assert counts=={1:6763,2:1527,3:762,4:227,5:77,6:13,7:3}
report=dict(program=sha256(SELF.read_bytes()).hexdigest(),topics=sha256(m.SELF.with_suffix('.json').read_bytes()).hexdigest(),
            bare=len(result),qualified=sum(result.values()),shared=sum(n>1 for n in result.values()),
            byMultiplicity={str(n):counts[n] for n in sorted(counts)})
out=SELF.with_suffix('.json')
if out.exists():assert report==json.loads(out.read_bytes())
else:
    with out.open('x',encoding='utf8',newline='\n') as f:
        json.dump(report,f,indent=2)
        f.write('\n')
print(report)
