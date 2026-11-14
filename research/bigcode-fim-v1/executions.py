"""Record the actual Python return values from the four authored cup function combinations."""
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2] / 'labs/188-code-hole'
cases = json.loads((LAB/'cases.json').read_bytes())
results = []
for case in cases:
    for patch in cases:
        program = case['prefix']+patch['middle']+case['suffix']
        env = {'__builtins__':{'max':max}}
        exec(compile(program,'<authored cup exercise>','exec'),env)
        for cups, broken, expected in case['tests']:
            try:
                value = env['remaining'](cups,broken)
            except NameError as exc:
                assert case['id'] != patch['id'] and exc.name in ('balance','count')
                status, display = 'NameError', 'NameError（找不到 '+exc.name+'）'
            else:
                assert case['id'] == patch['id'] and json.loads(json.dumps(value))==expected
                status, display = 'returned', repr(value)
            results.append(dict(case=case['id'],patch=patch['id'],input=[cups,broken],status=status,display=display))
(LAB/'executions.json').write_bytes((json.dumps(results,indent=2,ensure_ascii=False)+'\n').encode())
print(len(results))
