"""Root review: independent Decimal BCE, gradients and the saved scalar updates."""
from decimal import Decimal, localcontext
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/22-constitutional-feedback'
SOURCE = LAB / 'constitutional_feedback.py'
REPORT = LAB / 'validation/default/report.json'
spec = importlib.util.spec_from_file_location('reviewed_cai_lab', SOURCE)
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

def reference(a, b, q):
    with localcontext() as context:
        context.prec = 60
        da, db, target = map(lambda x: Decimal(str(x)), (a, b, q))
        p = da.exp() / (da.exp() + db.exp())
        loss = -target*p.ln() - (1-target)*(1-p).ln()
        gradient = p-target
        return float(p), float(loss), float(gradient)

def close(a, b, tolerance=3e-13):
    assert math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance), (a, b)

report = json.loads(REPORT.read_text(encoding='utf-8'))
assert report['reproduction']['script_sha256'] == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
assert report['inputs']['feedback_probability_origin'].startswith('synthetic input')
saved_rows = list(report['updates'].values()) + [report['swapped_clamped_update']]
saved_rows += [report['direction_counterexample'][name] for name in ('hard','clamped')]
for row in saved_rows:
    a, b = (row['before'][key] for key in ('score_a','score_b'))
    p, loss, g = reference(a,b,row['target_a'])
    close(row['before']['probability_a'],p); close(row['before']['loss'],loss)
    close(row['gradients']['score_a'],g); close(row['gradients']['score_b'],-g)
    new_a, new_b = a-row['learning_rate']*g, b+row['learning_rate']*g
    close(row['after']['score_a'],new_a); close(row['after']['score_b'],new_b)
    new_p,new_loss,_ = reference(new_a,new_b,row['target_a'])
    close(row['after']['probability_a'],new_p); close(row['after']['loss'],new_loss)

rng = random.Random(20260919)
max_difference_error = 0.0
for _ in range(40):
    a, b, q = rng.uniform(-8,8), rng.uniform(-8,8), rng.uniform(.01,.99)
    p, loss, g = reference(a,b,q)
    actual = lab.one_update(a,b,q,.2)
    close(actual['before']['probability_a'],p)
    close(actual['before']['loss'],loss)
    close(actual['gradients']['score_a'],g)
    epsilon = 1e-5
    for index, expected in ((0,g),(1,-g)):
        plus, minus = [a,b], [a,b]
        plus[index] += epsilon; minus[index] -= epsilon
        # Evaluate an independent 60-digit objective, not the lab's BCE expression.
        difference = (reference(*plus,q)[1]-reference(*minus,q)[1])/(2*epsilon)
        max_difference_error = max(max_difference_error,abs(difference-expected))
        close(difference,expected,2e-9)

checks = subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'check_examples.py')],
                        cwd=ROOT,capture_output=True,text=True,encoding='utf-8',check=True)
result = {
    'scope':'Root independent arithmetic and actual author behavior checks; no language-model training.',
    'saved_rows_recomputed':len(saved_rows),
    'independent_random_cases':40,
    'objective':'60-digit Decimal BCE from normalized exponentials; gradients p-q',
    'maximum_finite_difference_error':max_difference_error,
    'lab_checks':15,
    'test_output':checks.stderr,
    'script_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    'report_sha256':hashlib.sha256(REPORT.read_bytes()).hexdigest(),
    'python':sys.version.split()[0],
}
(ROOT/'research/reading/claude-constitutional-root-validation.json').write_text(
    json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({key:value for key,value in result.items() if key!='test_output'}))
