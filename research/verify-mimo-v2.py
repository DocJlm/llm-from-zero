"""Root review: fixed source bytes, high-precision arithmetic and article snippets."""
from decimal import Decimal as D, getcontext
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / 'research/reading'
LAB = ROOT / 'labs/19-mimo-v2-flash'
evidence = json.loads((READING/'mimo-v2-flash-config-evidence.json').read_text(encoding='utf-8'))
cache = ROOT / '.references/huggingface/XiaomiMiMo/MiMo-V2-Flash' / evidence['commit'] / 'config.json'
if not cache.exists():
    request = urllib.request.Request(evidence['url'], headers={'User-Agent': 'llm-from-zero-research'})
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = response.read(2_000_001)
    assert len(raw) <= 2_000_000
    assert hashlib.sha256(raw).hexdigest() == evidence['sha256']
    cache.parent.mkdir(parents=True, exist_ok=True)
    with cache.open('xb') as stream:
        stream.write(raw)
raw = cache.read_bytes()
assert hashlib.sha256(raw).hexdigest() == evidence['sha256']
config = json.loads(raw)
assert config == evidence['config']
assert config['hybrid_layer_pattern'].count(1) == 39
assert config['moe_layer_freq'] == [0]+[1]*47
freeze = json.loads((READING/'mimo-v2-flash-freeze.json').read_text(encoding='utf-8'))
for item in freeze['files']:
    if item['path'].startswith('labs/') or item['path'].endswith('/report.json'):
        assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest() == item['sha256']
r = json.loads((READING/'mimo-v2-lab19-run/report.json').read_text(encoding='utf-8'))
getcontext().prec = 50
def close(a, b):
    assert math.isclose(float(a), float(b), rel_tol=2e-12, abs_tol=2e-12), (a,b)
for row in r['sink_sweep']:
    denominator = D(2)+D(str(row['sink'])).exp()
    close(row['real_mass'], D(2)/denominator)
    for value in row['output']:
        close(value, D(2)/denominator)
for row in r['kv']:
    total = 0
    for layer in config['hybrid_layer_pattern']:
        if layer:
            total += min(row['tokens'], config['sliding_window']) * config['swa_num_key_value_heads'] * (config['swa_head_dim']+config['swa_v_head_dim'])
        else:
            total += row['tokens'] * config['num_key_value_heads'] * (config['head_dim']+config['v_head_dim'])
    assert total*row['batch']*row['bytes_per_element'] == row['main_bytes']
z = [D(str(x)) for x in r['kl']['student_logits']]
q = [D(str(x)) for x in r['kl']['teacher']]
def loss(logits):
    e = [value.exp() for value in logits]
    p = [value/sum(e) for value in e]
    return sum(pi*(pi/qi).ln() for pi,qi in zip(p,q))
close(loss(z), r['kl']['reverse_kl_nats'])
h = D('1e-12')
numeric = []
for j in range(len(z)):
    plus, minus = z.copy(), z.copy()
    plus[j] += h
    minus[j] -= h
    numeric.append((loss(plus)-loss(minus))/(2*h))
    close(numeric[-1], r['kl']['direct_gradient'][j])
    close(numeric[-1], r['kl']['importance_expected_gradient'][j])
page = ROOT/'docs/zh-cn/labs/mimo-v2-flash.md'
results = []
for number, code in enumerate(re.findall(r'```python\n(.*?)\n```', page.read_text(encoding='utf-8'), re.S), 1):
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', code],
                            cwd=LAB, capture_output=True, text=True, encoding='utf-8', check=True)
    results.append({'block': number, 'stdout': result.stdout})
checks = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(LAB/'check_examples.py')],
                        capture_output=True, text=True, encoding='utf-8', check=True)
out = {'fixed_config_sha256': evidence['sha256'], 'decimal_precision': 50,
       'decimal_central_difference': [str(v) for v in numeric],
       'sink_rows_recomputed': 3, 'kv_rows_from_config': 3, 'article_blocks': results,
       'behavior_checks': checks.stdout+checks.stderr,
       'scope': 'constructed arithmetic only; no weights, training, GPU or throughput'}
(READING/'mimo-v2-root-validation.json').write_text(json.dumps(out, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'article_blocks': len(results), 'behavior_checks': 16, 'decimal_replay': 'passed',
                  'fixed_config': 'sha256 matched'}, ensure_ascii=False))
