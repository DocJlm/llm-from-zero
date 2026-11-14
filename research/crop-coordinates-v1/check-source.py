"""Compare both edge conventions to the pinned ScreenSpot-Pro positive-point evaluator."""
import ast
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'labs/181-crop-coordinates'))
from run import evaluate

manifest = json.loads((ROOT/'research/manifests/screenspot-pro-eval-20261114.json').read_bytes())
entry = next(r for r in manifest['files'] if r['path'] == 'eval_screenspot_pro.py')
source = (ROOT/manifest['snapshot']/entry['path']).read_bytes()
assert sha256(source).hexdigest() == entry['sha256']
module = ast.parse(source)
module.body = [f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == 'eval_sample_positive_gt']
assert len(module.body) == 1
space = {}
exec(compile(module, entry['path'], 'exec'), space)
score = space['eval_sample_positive_gt']
plans = json.loads((ROOT/'labs/181-crop-coordinates/plans.json').read_bytes())
half, closed = (evaluate(plans, flag) for flag in (False, True))
diffs = []
with redirect_stdout(StringIO()):
    for plan, a, b in zip(plans, half['plans'], closed['plans'], strict=True):
        sample = dict(bbox=plan['target'], img_size=plan['size'])
        for i, (p,q) in enumerate(zip(a['points'], b['points'], strict=True),1):
            x, y = (float(Fraction(q[k])/n) for k,n in zip(('x','y'),plan['size'],strict=True))
            assert p['x']==q['x'] and p['y']==q['y']
            assert score(sample, {'point':[x,y]}) == ('correct' if q['inside'] else 'wrong')
            if p['inside'] != q['inside']:
                diffs.append(dict(plan=plan['name'],attempt=i,x=q['x'],y=q['y']))
        assert score(sample, {'point':None}) == 'wrong_format'
assert [r['hits'] for r in closed['plans']] == [3,2,1,0]
assert len(diffs)==2
result = dict(revision=manifest['revision'], points_checked=16, missing_point_cases=4, changed=diffs,
              per_attempt=[half['mean_per_plan'],closed['mean_per_plan']], oracle=[half['any_of_four'],closed['any_of_four']])
(HERE/'reference-check.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print(result)
