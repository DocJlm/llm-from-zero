"""Original small arithmetic and reviewed TaskVector API checks; no model loading."""
from pathlib import Path
from fractions import Fraction as F
from statistics import mean
import contextlib
import hashlib
import importlib.util
import io
import json
import math
import torch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / '.references/merging-primary/task-arithmetic-code/repository/src/task_vectors.py'
OUT = ROOT / 'research/reading/task-arithmetic-primary-arithmetic.json'
records = []

def check(name, actual, expected, context):
    assert actual == expected, (name, actual, expected)
    records.append({'check': name, 'actual': actual, 'expected': expected, 'context': context, 'passed': True})

def fractions(xs):
    return [F(str(x)) for x in xs]

# Direct transcription of paper table7 (p20), not measurements from a new run.
pre = fractions([77.8, 55.4, 60.2, 50.6, 76.4, 71.0, 68.3, 58.6])
negative = fractions([32.0, 26.7, 7.33, 6.45, 2.69, 19.7, 50.8, 6.71])
control = fractions([72.4, 72.2, 73.3, 72.2, 74.9, 72.9, 72.6, 72.7])
check('table7_pre_mean', float(mean(pre)), 64.7875, 'eight target accuracies, percent units')
check('table7_negative_mean', float(mean(negative)), 19.0475, 'eight target accuracies')
check('table7_control_mean', float(mean(control)), 72.9, 'control is ImageNet, not every other task')
check('table7_difference_before_rounding', float(mean(pre)-mean(negative)), 45.74, 'table1 display64.8-19.0=45.8; do not confuse rounding stages')
check('table2_toxic_proportion_ratio', float(F('4.8') / F('.8')), 6.0, 'relative ratio, absolute drop4pp; cited results')
check('table12_zero_shot_gain_pp', round(float(mean([F('.832')-F('.793'), F('.858')-F('.820'), F('.908')-F('.882')]) * 100),10), 3.4333333333, 'three rounded averages; ~3.4pp, not percent relative')
check('table12_subgroup_counterexample_pp', float((F('.802')-F('.810'))*100), -.8, 'B32 four samples/class Sketch-A declines; average can improve')
check('two_task_pairs', math.comb(8, 2), 28, 'figure2')
check('all_task_subsets', 2**8, 256, 'figure3 includes empty subset; PDF superscript lost in text')
check('scale_grid_counts', [len(range(21)), len(range(11))**2, len(range(11))**3], [21, 121, 1331], '0..1 inclusive, steps.05/.1/.1; E3 10^3 shorthand not exact count')

# Affine identity: n-task arithmetic is not necessarily a convex average.
base, a, b = fractions([3, -2]), fractions([4, 8]), fractions([-6, 1])
tau_a = [x-y for x,y in zip(a,base)]
tau_b = [x-y for x,y in zip(b,base)]
merged = [p+F(1,2)*(u+v) for p,u,v in zip(base,tau_a,tau_b)]
check('two_tasks_half_equals_endpoint_average', list(map(float, merged)), list(map(float, [(x+y)/2 for x,y in zip(a,b)])), 'AppendixA exact algebra, arbitrary two-dimensional values')
check('eight_tasks_point3_base_coefficient', float(1-8*F('.3')), -1.4, 'weights sum1 but negative coefficient: affine, not convex')

# Same function, same architecture, permuted coordinates; naive average is different.
def relu_network(w1, w2, x):
    return sum(o*max(0, sum(w*v for w,v in zip(row,x))) for row,o in zip(w1,w2))
w1, w2 = [[1.,0.],[0.,1.]], [1.,-1.]
permuted1, permuted2 = w1[::-1], w2[::-1]
average1 = [[(a+b)/2 for a,b in zip(r,s)] for r,s in zip(w1,permuted1)]
average2 = [(a+b)/2 for a,b in zip(w2,permuted2)]
probes = [[1.,0.],[0.,1.],[2.,-3.],[-1.,-2.]]
check('permutation_preserves_original_function', [relu_network(w1,w2,x) for x in probes], [relu_network(permuted1,permuted2,x) for x in probes], 'original authored two-hidden-unit ReLU example, no fit')
check('naive_weight_average_changes_function', [relu_network(w1,w2,[1.,0.]),relu_network(average1,average2,[1.,0.])], [1.,0.], 'architecture and function equality do not align hidden-unit coordinates')
# Orthogonal Euclidean directions can have nonzero quadratic interaction.
u, v, h = [1.,0.], [0.,1.], [[1.,.9],[.9,1.]]
check('orthogonal_euclidean_but_hessian_cross', [sum(a*b for a,b in zip(u,v)), sum(u[i]*h[i][j]*v[j] for i in range(2) for j in range(2))], [0.,.9], 'e1 dot e2=0; e1^T [[1,.9],[.9,1]] e2=.9. Next check independently expands quadratic.')
def q(x):
    return F(1,2)*(x[0]**2 + 2*F('.9')*x[0]*x[1]+x[1]**2)
check('quadratic_interaction', float(q([F(1),F(1)])-q([F(1),F(0)])-q([F(0),F(1)])), .9, 'positive definite Hessian; near orthogonality alone is no guarantee')
# Two exact updates on L(theta)=.5(theta-1)^2 distinguish negate endpoint vs ascent.
down, up = F(0), F(0)
for _ in range(2):
    down -= F('.1') * (down-1)
    up += F('.1') * (up-1)
check('negate_finetune_vs_gradient_ascent', [float(-down), float(up)], [-.19,-.21], 'one-step equality does not imply multi-step equality')

# Import only the fully read small official source. Pass authored tensors through vector=.
# Never call torch.load, apply_to, training, or any external model constructor.
spec = importlib.util.spec_from_file_location('reviewed_official_task_vectors', SRC)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
T = module.TaskVector
ta, tb = T(vector={'w':torch.tensor([2.,-1.])}), T(vector={'w':torch.tensor([3.,5.])})
check('official_add_neg', (ta+(-tb)).vector['w'].tolist(), [-1.,-6.], 'fully read official source, original two-number tensors')
check('official_sum', sum([ta,tb]).vector['w'].tolist(), [5.,4.], 'integer0 __radd__ path')
try:
    ta-tb
except TypeError as error:
    check('readme_subtraction_not_implemented', type(error).__name__, 'TypeError', 'README C+B-A requires __sub__; present version supports C+B+(-A)')
else:
    raise AssertionError('expected frozen source to lack __sub__')
captured = io.StringIO()
with contextlib.redirect_stdout(captured):
    partial = ta + T(vector={'other':torch.tensor([8.,9.])})
check('official_missing_keys_are_skipped', sorted(partial.vector), [], 'warning rather than strict coordinate-identity rejection')
broadcasted = ta + T(vector={'w':torch.tensor([[10.,20.]])})
check('official_shape_broadcast_not_rejected', list(broadcasted.vector['w'].shape), [1,2], 'toy shape mismatch is broadcast by Torch; callers must validate exact shapes')

result = {'schema':'task-arithmetic-original-checks-v1', 'torch_version':torch.__version__,
          'execution':'CPU scalars and original tiny tensors only; no model loading, training, data acquisition or full quality reproduction',
          'source': {'path':SRC.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(SRC.read_bytes()).hexdigest()},
          'checks':records, 'count':len(records), 'all_passed':all(r['passed'] for r in records),
          'captured_upstream_warning':captured.getvalue()}
with OUT.open('x', encoding='utf-8', newline='\n') as stream:
    json.dump(result,stream,ensure_ascii=False,indent=2)
    stream.write('\n')
print(json.dumps({'checks':len(records),'all_passed':result['all_passed']},ensure_ascii=False))
