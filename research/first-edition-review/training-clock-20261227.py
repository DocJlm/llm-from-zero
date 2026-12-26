from pathlib import Path
import ast, re, sys, json, subprocess
from fractions import Fraction
from hashlib import sha256

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
UNIT = ROOT/'docs/zh-cn/course/12-training-systems'
RATE = UNIT/'training-profiling.md'
BUDGET = UNIT/'training-plan-and-recovery.md'
REPORT = ROOT/'research/manifests/nanochat-rates-20261227.json'


def verify():
    book = RATE.read_text('utf8').split('{#count-whole-update}',1)[1].split('\n## 3.',1)[0]
    snippet, = re.findall(r'```python\n(.*?)\n```', book, flags=re.S)
    assert snippet.count('rounds = 4')==1
    assert [type(node).__name__ for node in ast.parse(snippet).body] == [
        'Assign','Assign','Assign','Expr','Expr']
    records = json.loads(REPORT.read_bytes())['comparison']
    results = {}
    for count in (4,1):
        source = snippet.replace('rounds = 4','rounds = '+str(count))
        proc = subprocess.run([sys.executable,'-B','-I','-S','-X','utf8','-c', source],
                              capture_output=True, timeout=10, check=True)
        assert not proc.stderr
        first,second = [int(n) for n in proc.stdout.splitlines()]
        case, = [t for t in records['examples'] if t['accumulation']==count]
        assert (first,second)==(case['old'],case['corrected'])==(256,256*count)
        results[str(count)] = [first,second]
    for q in (64,256,1024):
        assert f'{q:,}' in book
    row = records['displayedRows'][0]
    assert row['fromDisplay']==[83385,333542] and row['bounds'][1]==[333540,333543]
    assert all(k in book for k in ('1,571.88','83,385','131,072','524,288','33.35 万','131,071'))
    last = records['examples'][-1]
    assert last['old']*last['accumulation']==18 and last['corrected']==20
    text = BUDGET.read_text('utf8')
    assert re.search(r'\| B \| 8 \| 2 \| 5120 \| 16 \|', text)
    section = text.split('{#device-seconds}',1)[1].split('\n## 5.',1)[0]
    cost = [Fraction(9*8*units,3600) for units in (2,1)]
    assert all(f'{float(c):.2f}' in section for c in cost)
    return dict(script=digest(SELF), inputs=[digest(r) for r in (RATE,BUDGET,REPORT)],
                snippet=sha256(snippet.encode()).hexdigest(), python=sys.version.split()[0],
                lines=results, assumedCurrencyPerHour=9, cost=[str(c) for c in cost],
                timingOrBillingMeasured=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=verify()
    print(result['lines'],result['cost'])
    destination=SELF.with_suffix('.json')
    if destination.is_file():
        assert json.loads(destination.read_bytes())==result
    else:
        with destination.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
